# Kal Wale Tum

Your future self calls you, in your own voice, until you start the thing you are avoiding.

Built for the Sarvam Year-End Hackathon, track: Stop Procrastinating.

## How it works

1. Record 10 to 15 seconds of your own voice.
2. Say what you are putting off.
3. Answer the incoming call from 31 December. Make your excuses; future you argues back in Hinglish.
4. Agree to a 10 minute first step. A timer runs, then future you calls back.

## Sarvam products used

| Product | Used for |
|---|---|
| Voice cloning (beta) | Future you speaks in your voice |
| Saaras v4 | Understanding what you say, code-mixed |
| Sarvam 105B Conversations | What future you says |
| Bulbul v4 Flash | Backup voice if cloning fails |

## Run it

You need Python 3.11 or newer and a Sarvam API key.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create a `.env` file containing `SARVAM_API_KEY=your_key`, then:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --port 8000
```

Open http://localhost:8000 and allow the microphone.

## Your voice

Your recording stays in the browser tab and is sent with each turn to Sarvam to generate the reply. The app does not save it or create a stored voice. Only record your own voice.

## Status

Working: record, incoming call, conversation, 10 minute timer, callback.

Coming next: photo proof of the work, and a hosted link.
