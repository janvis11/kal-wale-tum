# Kal Wale Tum

Your future self calls you, in your own voice, until you start the thing you are avoiding.

Built for the Sarvam Year-End Hackathon, track: Stop Procrastinating.

## How it works

1. Record 10 to 15 seconds of your own voice and type what you are putting off.
2. Answer the incoming call from 31 December.
3. The agent does the first step: it writes the email, message or outline and puts it on your screen.
4. It asks for the details only you know and rewrites the draft.
5. If you go quiet or miss the call, it keeps calling back until you finish or press Stop until the task is proven done or you press Stop. Saying "in 5 minutes" keeps it quiet for 5 minutes. You record your voice once. With notifications allowed it can call even after the tab is closed, as long as the browser is still running and the app's server is up.
6. It starts a 10 minute timer when you say you will finish.
7. To stop the calls you have to show proof: paste what you wrote or describe what you did. A separate strict check rejects "done", promises and unfilled blanks. A Stop button is always there.

## The agent's tools

| Tool | What it does |
|---|---|
| `write_draft` | Writes or rewrites the first step on your screen |
| `start_timer` | Starts the 10 minute timer once you say you will do it |
| `set_callback` | Rings you again after the time you ask for |

It does not send anything for you: you copy the draft and send it yourself.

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

Your recording is sent with each turn to Sarvam to generate the reply. It is kept in your browser's storage so you only record once; "Forget my voice" deletes it. The server does not save it and no stored voice is created. Only record your own voice.

## Status

Working: record, incoming call, conversation, drafting, 10 minute timer, callback.

Coming next: photo proof of the work, and a hosted link.

A public copy limits calls per visitor and per day, to protect the API credits.
