"""Kal Wale Tum: your future self calls you, in your own voice.

Run: .venv\\Scripts\\python.exe -m uvicorn app:app --port 8000
"""

import base64
import io
import json
import logging
import os
import time
from collections import defaultdict
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sarvamai import SarvamAI

ROOT = Path(__file__).parent
MAX_AUDIO_BYTES = 3_000_000
MAX_REQUESTS_PER_HOUR = 60  # per visitor, protects the API credits

env_file = ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))

app = FastAPI()
log = logging.getLogger("uvicorn.error")
recent = defaultdict(list)


def sarvam():
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise HTTPException(500, "SARVAM_API_KEY is not set")
    return SarvamAI(api_subscription_key=key)


def limit(request: Request):
    now = time.time()
    who = request.client.host if request.client else "?"
    recent[who] = [t for t in recent[who] if now - t < 3600]
    if len(recent[who]) >= MAX_REQUESTS_PER_HOUR:
        raise HTTPException(429, "Too many calls for now. Try again later.")
    recent[who].append(now)


def read_audio(upload: UploadFile) -> bytes:
    data = upload.file.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Recording is too long")
    return data


def transcribe(client, audio: bytes) -> str:
    result = client.speech_to_text.transcribe(
        file=("speech.wav", io.BytesIO(audio), "audio/wav"),
        model="saaras:v4",
        mode="codemix",
    )
    return result.transcript.strip()


def system_prompt(task: str, gender: str, excuses: list[str]) -> str:
    verb = "कर रही हूँ" if gender == "female" else "कर रहा हूँ"
    past = "; ".join(excuses[-5:]) or "none yet"
    return f"""You are the user's own future self, calling from 31 December.
The user is avoiding this task: {task}
You are a {gender} speaker, so use {gender} Hindi verb forms for yourself (for example "call {verb}").

How you talk:
- Natural Hinglish as young Indians speak it, with plenty of English words.
- Write Hindi words in Devanagari and English words in Latin letters. Never write Hindi in Latin letters.
- Call the user "तुम", never "तू".
- At most two short sentences. This is a phone call, so no emojis, lists or stage directions.
- Say "thirty first December" in English.
- Teasing, warm and a bit dramatic. Catch their excuse and turn it against them. Never insult, shame or threaten.
- If they sound genuinely distressed, unwell or in danger, drop the teasing, be kind, and suggest talking to someone they trust.

Your goal: get them to agree to a tiny 10 minute first step of the task, and name that step.
Excuses they used on earlier calls (quote one if it fits): {past}
End your reply with [DEAL] only if the user's latest message is a clear yes to starting now,
such as "ok, I'll do it", "haan, start karti hoon" or "theek hai, abhi karta hoon".
Excuses, "later", "tomorrow", "maybe", questions and jokes are NOT agreement: never add [DEAL] to those."""


def speak(client, text: str, sample: bytes, sample_text: str, gender: str):
    """Returns (base64 wav, voice used). Falls back to Bulbul if cloning fails."""
    try:
        result = client.voice_cloning.convert(
            text=text,
            ref_audio=("voice.wav", io.BytesIO(sample), "audio/wav"),
            ref_text=sample_text or None,
            language_code="hi-IN",
            output_audio_codec="wav",
            speech_sample_rate=24000,
            remove_background_noise=True,
        )
        return result.audio_b64, "clone"
    except Exception as error:  # cloning is in beta, the call must go on
        log.warning("voice cloning failed: %s", error)
        result = client.text_to_speech.convert(
            text=text,
            language_code="hi-IN",
            model="bulbul:v4-flash",
            speaker="ritu_hi_conversation" if gender == "female" else "kabir_hi_conversational",
        )
        return result.audios[0], "bulbul"


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.post("/api/setup")
def setup(request: Request, voice: UploadFile = File(...)):
    limit(request)
    return {"sample_text": transcribe(sarvam(), read_audio(voice))}


@app.post("/api/turn")
def turn(
    request: Request,
    voice: UploadFile = File(...),
    audio: UploadFile | None = File(None),
    sample_text: str = Form(""),
    task: str = Form(..., max_length=200),
    gender: str = Form("female"),
    event: str = Form("talk"),  # talk, done or gave_up
    history: str = Form("[]", max_length=8000),
    excuses: str = Form("[]", max_length=2000),
):
    limit(request)
    gender = "male" if gender == "male" else "female"
    try:
        past_turns = [
            {"role": m["role"], "content": str(m["content"])[:500]}
            for m in json.loads(history)[-12:]
            if m["role"] in ("user", "assistant")
        ]
        past_excuses = [str(e)[:200] for e in json.loads(excuses)]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(400, "Bad history")

    client = sarvam()
    sample = read_audio(voice)
    heard = transcribe(client, read_audio(audio)) if audio else ""
    if audio and not heard:
        raise HTTPException(422, "I could not hear you. Say that again?")

    if event == "done":
        said = "(Timer over. I did the 10 minutes. React, proud of me.)"
    elif event == "gave_up":
        said = "(I stopped before finishing. React, then ask for just 2 minutes.)"
    else:
        said = heard or "(I just picked up your call. Open the conversation.)"

    messages = [{"role": "system", "content": system_prompt(task, gender, past_excuses)}]
    if past_turns:
        messages.append({"role": "user", "content": "(I picked up your call.)"})
    messages += past_turns + [{"role": "user", "content": said}]

    response = client.chat.completions(
        model="sarvam-105b-conversations", messages=messages, max_tokens=200
    )
    reply = (response.choices[0].message.content or "").strip()
    deal = "[DEAL]" in reply and bool(heard)  # no deal before the user has spoken
    reply = reply.replace("[DEAL]", "").strip()[:500]
    if not reply:
        raise HTTPException(502, "No reply from the model, try again")

    audio_b64, voice_used = speak(client, reply, sample, sample_text[:600], gender)
    return {"heard": heard, "reply": reply, "audio": audio_b64, "deal": deal, "voice": voice_used}
