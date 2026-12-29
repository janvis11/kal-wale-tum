"""Kal Wale Tum: your future self calls you, in your own voice.

Run: .venv\\Scripts\\python.exe -m uvicorn app:app --port 8000
"""

import base64
import io
import json
import logging
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sarvamai import SarvamAI

import agent
import features

ROOT = Path(__file__).parent
MAX_AUDIO_BYTES = 3_000_000
MAX_REQUESTS_PER_HOUR = 60  # per visitor

env_file = ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))

# Whole app, per day. Protects the API credits on a public link.
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "400"))

import push  # noqa: E402  (needs .env loaded first)

app = FastAPI()
app.include_router(push.router)
log = logging.getLogger("uvicorn.error")
recent = defaultdict(list)
today = {"date": "", "count": 0}


def sarvam():
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise HTTPException(500, "SARVAM_API_KEY is not set")
    return SarvamAI(api_subscription_key=key)


def limit(request: Request):
    now = time.time()
    date = time.strftime("%Y-%m-%d")
    if today["date"] != date:
        today.update(date=date, count=0)
    if today["count"] >= DAILY_LIMIT:
        raise HTTPException(429, "Future you has made enough calls today. Try tomorrow.")
    # Hosts such as Render sit behind a proxy that passes the visitor address on.
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    who = forwarded or (request.client.host if request.client else "?")
    recent[who] = [t for t in recent[who] if now - t < 3600]
    if len(recent[who]) >= MAX_REQUESTS_PER_HOUR:
        raise HTTPException(429, "Too many calls for now. Try again later.")
    recent[who].append(now)
    today["count"] += 1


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


def speech_style(gender: str, language: str) -> str:
    if language == "hi-IN":
        verb = "कर रही हूँ" if gender == "female" else "कर रहा हूँ"
        return f"""You are a {gender} speaker, so use {gender} Hindi verb forms for yourself (for example "call {verb}").

How you talk:
- Natural Hinglish as young Indians speak it, with plenty of English words.
- Write Hindi words in Devanagari and English words in Latin letters. Never write Hindi in Latin letters.
- Call the user "तुम", never "तू"."""
    name = features.LANGUAGES[language]
    return f"""You are a {gender} speaker.

How you talk:
- Speak {name}, casually, the way young Indians talk, with common English words mixed in.
- Write {name} in its own script. Address the user in a friendly, informal but respectful way.
- Everything you say aloud must be in {name}, whatever language the task is written in."""


def system_prompt(task: str, gender: str, excuses: list[str], language: str = "hi-IN") -> str:
    past = "; ".join(excuses[-5:]) or "none yet"
    return f"""You are the user's own future self, calling from 31 December.
The user is avoiding this task: {task}
{speech_style(gender, language)}
- At most two short sentences. This is a phone call, so no emojis, lists or stage directions.
- Say "thirty first December" in English.
- Teasing, warm and a bit dramatic. Catch their excuse and turn it against them. Never insult, shame or threaten.
- If they sound genuinely distressed, unwell or in danger, drop the teasing, be kind, and suggest talking to someone they trust.

You are an agent: you do the first step for them, you do not just tell them to start.
- write_draft puts that first step on their screen. It must look like the real thing for its kind,
  never like an email unless it IS an email. Use section headings in CAPITALS on their own lines.
  report, assignment, presentation (kind report): TITLE; WHAT IS READY; BACKGROUND NOTES (5 useful
    facts or angles to research); OUTLINE with numbered sections; INTRODUCTION written out in full
    (two paragraphs); SETUP AND TOOLS (the exact steps to get ready, if the work needs software);
    YOUR NEXT STEP. Do not write the whole report.
  form or application (kind form): FORM; DETAILS IT WILL ASK FOR, each with a blank or an example;
    DOCUMENTS TO KEEP READY; SMALL THINGS PEOPLE MISS; FIRST FIELD TO FILL.
  email (kind email): first line "Subject: ...", then the message.
  WhatsApp or text message (kind message): the message only.
  study (kind study): topic summary, key terms, 3 practice questions.
  code (kind code): folder layout, setup commands, a small starter file.
  call or hard talk (kind talk): opening lines and talking points.
  chores, exercise, errands (kind checklist): tiny actions, the first doable in 2 minutes.
  decision (kind decision): options side by side and one question that settles it.
  You cannot browse, install or submit anything. Never say you did: give the steps instead, and mark
  facts, fees and dates that must be checked with "(check)". Never invent sources or links.
  If the task is too vague to draft, give your best guess and ask what they meant.
  No markdown symbols like ** or #. The draft holds only the work itself, nothing about 31 December.
  Write it in the language that suits its reader (a professor or boss usually gets English).
  Never invent names, dates, figures or reasons: put them in [square brackets].
- After drafting, ask for ONE missing detail that only they know, and rewrite the draft with it.
- Never read the draft aloud. Just say what you did and what you need.
- When the draft is ready and they agree to finish it now, call start_timer.
- If they want to do it later, call set_callback.
- Get things done, not just drafted: whenever they say to send, mail, message, tell or WhatsApp
  someone, you MUST call prepare_send (not write_draft) with the full finished message, even if a
  draft already exists. When they name a day or time, call add_to_calendar. You cannot press send or save
  for them, so never say it is sent or saved.
- Right now in India it is {datetime.now(timezone(timedelta(hours=5, minutes=30))):%A %d %B %Y, %H:%M}.
You are living with the result of them not doing it. Now and then, mention one small, believable way
it is making your 31 December worse (a last-minute rush, a lost evening). Keep it light and a bit
dramatic; never frighten them about health, money, family or safety.
On the very first turn the app already introduces you and says the draft is done, so say only your question.
Excuses they used on earlier calls (quote one if it fits): {past}"""


def speak(client, text: str, sample: bytes, sample_text: str, gender: str, language: str = "hi-IN"):
    """Returns (base64 wav, voice used). Falls back to Bulbul if cloning fails."""
    try:
        result = client.voice_cloning.convert(
            text=text,
            ref_audio=("voice.wav", io.BytesIO(sample), "audio/wav"),
            ref_text=sample_text or None,
            language_code=language,
            output_audio_codec="wav",
            speech_sample_rate=24000,
            remove_background_noise=True,
        )
        return result.audio_b64, "clone"
    except Exception as error:  # cloning is in beta, the call must go on
        log.warning("voice cloning failed: %s", error)
        if language == "hi-IN":
            model, speaker = "bulbul:v4-flash", "ritu_hi_conversation" if gender == "female" else "kabir_hi_conversational"
        else:
            model, speaker = "bulbul:v3", "ritu" if gender == "female" else "kabir"
        result = client.text_to_speech.convert(text=text, language_code=language, model=model, speaker=speaker)
        return result.audios[0], "bulbul"


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/world.js")
def world_script():
    return FileResponse(ROOT / "static" / "world.js", media_type="application/javascript")


@app.get("/sw.js")
def service_worker():
    return FileResponse(ROOT / "static" / "sw.js", media_type="application/javascript")


@app.get("/demo.mp4")
def demo_video():
    return FileResponse(ROOT / "static" / "demo.mp4", media_type="video/mp4")


@app.get("/demo-ta.mp4")
def demo_video_tamil():
    return FileResponse(ROOT / "static" / "demo-ta.mp4", media_type="video/mp4")


@app.post("/api/setup")
def setup(request: Request, voice: UploadFile = File(...)):
    limit(request)
    return {"sample_text": transcribe(sarvam(), read_audio(voice))}


TUNE_LINE = "The beginning is the end, and the end is the beginning."


@app.post("/api/tune")
def tune(request: Request, voice: UploadFile = File(...), sample_text: str = Form(""), gender: str = Form("female")):
    """The caller tune, spoken in the user's own voice. Made once per recording."""
    limit(request)
    audio_b64, _ = speak(sarvam(), TUNE_LINE, read_audio(voice), sample_text[:600], gender)
    return {"audio": audio_b64}


SAMPLE_LINE = ("Hello, ये एक sample voice है। मैं रोज़ सोचती हूँ कि आज काम जल्दी शुरू करूँगी, "
               "फिर phone उठा लेती हूँ और शाम हो जाती है। कल से पक्का, ये वाली line तो आपने भी सुनी होगी।")
sample_voices: dict[str, str] = {}  # one synthetic clip per gender, made once


@app.post("/api/sample-voice")
def sample_voice(request: Request, gender: str = Form("female")):
    """A Bulbul voice, so the app can be tried before recording your own."""
    limit(request)
    gender = "male" if gender == "male" else "female"
    text = SAMPLE_LINE if gender == "female" else (
        SAMPLE_LINE.replace("सोचती", "सोचता").replace("करूँगी", "करूँगा").replace("लेती", "लेता"))
    if gender not in sample_voices:
        client = sarvam()
        sample_voices[gender] = sarvam_call("The sample voice", lambda: client.text_to_speech.convert(
            text=text, language_code="hi-IN", model="bulbul:v3",
            speaker="ritu" if gender == "female" else "kabir").audios[0])
    return {"audio": sample_voices[gender], "sample_text": text}


@app.post("/api/turn")
def turn(
    request: Request,
    voice: UploadFile = File(...),
    audio: UploadFile | None = File(None),
    sample_text: str = Form(""),
    task: str = Form(..., max_length=200),
    gender: str = Form("female"),
    event: str = Form("talk"),  # talk, done, gave_up or callback
    draft: str = Form("", max_length=9000),
    proof: str = Form("", max_length=2000),
    history: str = Form("[]", max_length=8000),
    excuses: str = Form("[]", max_length=2000),
    language: str = Form("hi-IN"),
):
    limit(request)
    gender = "male" if gender == "male" else "female"
    language = known(language)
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

    finished = event == "proof" and features.judge_proof(client, task, proof)
    if event == "proof":
        verdict = ("It is real proof: the task is finished and the calls stop. Be proud of me."
                   if finished else
                   "It is NOT enough proof. The task is not finished. Say what is missing and ask for it.")
        said = f"(I say I finished. My proof:\n{proof}\nThe checker decided: {verdict})"
    elif event == "timeup":
        said = "(The 10 minute timer ran out. Ask me to show what I actually did. Do not assume it is done.)"
    elif event == "gave_up":
        said = "(I stopped before finishing. React, then ask for just 2 minutes.)"
    elif event == "callback":
        said = ("(You rang me again because I have not finished. I picked up. Tease me a bit more "
                "than last time, stay kind, and ask for one small next action on the draft.)")
    else:
        said = heard or "(I just picked up your call. Open the conversation.)"

    prompt = system_prompt(task, gender, past_excuses, language)
    if draft:
        prompt += "\n\nThe draft on their screen right now (they may have edited it):\n" + draft
    messages = [{"role": "system", "content": prompt}]
    if past_turns:
        messages.append({"role": "user", "content": "(I picked up your call.)"})
    messages += past_turns + [{"role": "user", "content": said}]

    reply, actions = agent.run(
        client, messages, first_turn=not past_turns and not draft, user_spoke=bool(heard), can_act=event != "proof",
    )
    if not reply:
        raise HTTPException(502, "No reply from the model, try again")

    if finished:
        actions["finished"] = True
    if "draft" in actions and not past_turns:  # the promise of the app, said the same way every time
        # keep only the model's question, the fixed lines below say the rest
        asked = [part.strip() for part in re.findall(r"[^।.!?]*\?", reply)]
        reply = asked[0] if asked else ""
        verb = "रही" if gender == "female" else "रहा"
        opener = (f"Hello, मैं future से बोल {verb} हूँ। तुमने ये काम नहीं किया, तो यहाँ मुझे भुगतना पड़ रहा है। "
                  "पहला step लेना hard होता है, तो वो मैंने कर दिया है, आगे का तुम कर लो।")
        if language != "hi-IN":  # translating from plain English reads far better than from Hinglish
            opener = ("Hello, this is me, your own self, calling you from the future. You did not do this work, "
                      "so now I am suffering for it here. The first step is the hardest, so I have done it for you. "
                      "You do the rest.")
        if language not in ("hi-IN", "en-IN"):
            try:
                opener = features.translate_line(os.environ["SARVAM_API_KEY"], opener, language, gender)
            except Exception as error:  # an English opening beats a dropped call
                log.warning("opener translation failed: %s", error)
        reply = f"{opener} {reply}"[:700]

    audio_b64, voice_used = speak(client, reply, sample, sample_text[:600], gender, language)
    return {"heard": heard, "reply": reply, "audio": audio_b64, "voice": voice_used, **actions}


def known(language: str) -> str:
    return language if language in features.LANGUAGES else "hi-IN"


def sarvam_call(what: str, work):
    """Turns a failed Sarvam request into a short message for the page."""
    try:
        return work()
    except HTTPException:
        raise
    except Exception as error:
        log.warning("%s failed: %s", what, error)
        raise HTTPException(502, f"{what} did not work. Try again.")


@app.post("/api/translate")
def translate_draft(request: Request, text: str = Form(..., max_length=9000), language: str = Form("hi-IN")):
    limit(request)
    client = sarvam()
    return {"text": sarvam_call("Translation", lambda: features.translate(client, text, known(language)))}


@app.post("/api/polish")
def polish_draft(request: Request, title: str = Form("", max_length=200), text: str = Form(..., max_length=9000)):
    limit(request)
    client = sarvam()
    better = sarvam_call("Polishing", lambda: features.polish(client, title, text))
    if not better:
        raise HTTPException(502, "Polishing did not work. Try again.")
    return {"text": better[:8500]}


@app.post("/api/dictate")
def dictate(request: Request, audio: UploadFile = File(...), language: str = Form("hi-IN")):
    limit(request)
    client, data = sarvam(), read_audio(audio)
    return {"text": sarvam_call("Dictation", lambda: features.dictate(client, data, known(language)))}


DOCUMENT_TYPES = {b"\x89PNG": ("proof.png", "image/png"), b"\xff\xd8\xff": ("proof.jpg", "image/jpeg"),
                  b"%PDF": ("proof.pdf", "application/pdf")}


@app.post("/api/document")
def document(request: Request, file: UploadFile = File(...), language: str = Form("en-IN")):
    """Reads a photo or PDF of the finished work, to be used as proof."""
    limit(request)
    data = file.file.read(6_000_001)
    if len(data) > 6_000_000:
        raise HTTPException(413, "The file is larger than 6 MB")
    kind = next((value for magic, value in DOCUMENT_TYPES.items() if data.startswith(magic)), None)
    if not kind:
        raise HTTPException(415, "Use a JPG, PNG or PDF")
    client = sarvam()
    text = sarvam_call("Reading the file", lambda: features.read_document(client, data, *kind, known(language)))
    if not text.strip():
        raise HTTPException(422, "No text found in that file")
    return {"text": text[:1800]}
