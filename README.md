# Kal Wale Tum

Your future self calls you, in your own voice, until you start the thing you are avoiding.

Built for the Sarvam Year-End Hackathon, track: Stop Procrastinating.

## How it works

**Demo video:** https://kal-wale-tum.onrender.com/demo.mp4

To try it without a microphone, press "Try with a sample voice" (a synthetic Bulbul voice), type a task and press Call.

1. Record 10 to 15 seconds of your own voice (once), pick a language and type what you are putting off.
2. Answer the incoming call from 31 December.
3. The agent does the first step in the right shape for the task: a report starter, a form checklist, an email, study notes. It is on your screen before you say a word.
4. It asks for the details only you know and rewrites the draft. You can also sharpen it or translate it.
5. It keeps calling until the task is proven done or you press Stop. Saying "in 5 minutes" keeps it quiet for 5 minutes. With notifications allowed it can reach you after the tab is closed, while the browser and the app's server are running.
6. It starts a 10 minute timer when you say you will start.
7. To stop the calls you show proof: paste your work, say what you did, or add a photo or PDF of it. "Done", promises and unfilled blanks are rejected. A Stop button is always there.

## Languages

Future you speaks Hindi (Hinglish), English, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia, in your cloned voice. The buttons and labels on screen are in English.

## The agent's tools

| Tool | What it does |
|---|---|
| `write_draft` | Writes or rewrites the first step on your screen |
| `start_timer` | Starts the 10 minute timer once you say you will do it |
| `set_callback` | Rings you again after the time you ask for |
| `prepare_send` | Has an email or WhatsApp message ready, one tap from sending |
| `add_to_calendar` | Prepares a calendar event for the time you name |

## Getting the task done

The agent takes each task to the last button, and you press it:

- Email: opens Gmail with the recipient, subject and message filled in.
- Message: opens WhatsApp with the text written.
- Report or assignment: downloads as a Word file.
- Deadline or study slot: opens a filled Google Calendar event.
- Chores and forms: a checklist you can tick.

It never sends or saves anything on its own.

## Sarvam products used

| Product | Used for | Code |
|---|---|---|
| Sarvam 105B | The agent: tool calling, drafts, what future you says | `agent.py` |
| Voice cloning (Content Studio) | Future you speaks in your voice | `app.py` |
| Saaras v4 | Understanding what you say on the call | `app.py` |
| Bulbul | Backup voice if cloning fails | `app.py` |
| Sarvam Prism | Deciding whether your proof shows finished work | `features.py` |
| Document AI | Reading a photo or PDF of your work | `features.py` |
| Mayura (Translate) | Translating your draft and the opening line | `features.py` |
| Dictate | Speaking your proof instead of typing it | `features.py` |
| Token Factory | "Make it better": a second pass by an open-weight model | `features.py` |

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

Your recording is sent with each turn to Sarvam to generate the reply. Files you add as proof go to Document AI and are not saved by this app. It is kept in your browser's storage so you only record once; "Forget my voice" deletes it. The server does not save it and no stored voice is created. Only record your own voice.

## Limits

- A closed tab gets a notification with the system sound. Your cloned voice plays while the tab is open, even in the background.
- A public copy limits calls per visitor and per day, to protect the API credits.
- Drafts are a starting point. The app does not browse the web or send anything for you.
