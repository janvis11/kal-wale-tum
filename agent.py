"""The agent behind future you: it does the first step with tools, then says one short line."""

import json
import re

MODEL = "sarvam-105b-conversations"


def _tool(name, description, properties):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": list(properties)},
        },
    }


TOOLS = [
    _tool(
        "write_draft",
        "Create or fully replace the first step of the user's task, already done for them, "
        "in whatever form fits that task. Never just advice about doing it.",
        {"kind": {"type": "string", "enum": ["report", "form", "email", "study", "code", "talk", "checklist", "decision", "message"]},
         "title": {"type": "string"}, "text": {"type": "string"}},
    ),
    _tool(
        "start_timer",
        "Start a 10 minute work timer. Use only after the user clearly says they will start now.",
        {"step": {"type": "string", "description": "What they will do in those 10 minutes"}},
    ),
    _tool(
        "set_callback",
        "Call the user back later. Use when they ask for time or name a time.",
        {"minutes": {"type": "integer"}},
    ),
    _tool(
        "prepare_send",
        "Put a ready-to-send email or WhatsApp message on screen. The user presses send themselves.",
        {"channel": {"type": "string", "enum": ["email", "whatsapp"]},
         "to": {"type": "string", "description": "Email address or phone number the user gave, else empty"},
         "subject": {"type": "string"}, "message": {"type": "string"}},
    ),
    _tool(
        "add_to_calendar",
        "Prepare a calendar event when the user names a day or time for the task or a deadline.",
        {"title": {"type": "string"},
         "start": {"type": "string", "description": "Local India time as YYYY-MM-DDTHH:MM"},
         "minutes": {"type": "integer"}},
    ),
]


def _arguments(call):
    try:
        value = json.loads(call.function.arguments or "{}")
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}


NUMBERS = {"ek": 1, "एक": 1, "do": 2, "दो": 2, "paanch": 5, "पांच": 5, "पाँच": 5, "five": 5,
           "das": 10, "दस": 10, "ten": 10, "pandrah": 15, "पंद्रह": 15, "bees": 20, "बीस": 20}


def promised_minutes(said: str):
    """'haan karti hu 5 min mein' -> 5. None when no time was named."""
    match = re.search(r"(?<![^\s])([0-9]+|" + "|".join(NUMBERS) + r")\s*(?:min|mins|minute|minutes|मिनट)", said.lower())
    if not match:
        return None
    value = match.group(1)
    return max(1, min(30, int(value) if value.isdigit() else NUMBERS[value]))


def run(client, messages, first_turn: bool, user_spoke: bool, can_act: bool = True):
    """One turn of the agent. Returns (spoken line, actions for the app to carry out)."""
    request = {"model": MODEL, "messages": messages, "tools": TOOLS, "max_tokens": 2500}
    if first_turn:  # the first step is always done before future you says anything
        request["tool_choice"] = {"type": "function", "function": {"name": "write_draft"}}
    elif not can_act:  # judging proof: nothing new to prepare, only something to say
        request["tool_choice"] = "none"
    message = client.chat.completions(**request).choices[0].message

    actions, calls, results = {}, [], []
    promise = promised_minutes(messages[-1]["content"]) if user_spoke else None
    for call in message.tool_calls or []:
        name, args, result = call.function.name, _arguments(call), "Done."
        if name == "write_draft" and str(args.get("text", "")).strip():
            actions["draft"] = {
                "title": str(args.get("title", "Draft"))[:120],
                "kind": str(args.get("kind", ""))[:20],
                "text": str(args["text"])[:8000],
            }
            result = "The draft is now on the user's screen."
        elif name == "prepare_send" and str(args.get("message", "")).strip():
            actions["send"] = {
                "channel": "whatsapp" if args.get("channel") == "whatsapp" else "email",
                "to": str(args.get("to", ""))[:120],
                "subject": str(args.get("subject", ""))[:200],
                # the subject has its own field, so it is not repeated at the top of the message
                "message": re.sub(r"^\s*subject\s*:[^\n]*\n+", "", str(args["message"]), flags=re.I)[:3000],
            }
            result = "It is ready on the user's screen. They still have to press send."
        elif name == "add_to_calendar" and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", str(args.get("start", ""))):
            try:
                length = max(5, min(480, int(args.get("minutes") or 30)))
            except (TypeError, ValueError):
                length = 30
            actions["event"] = {"title": str(args.get("title", "My task"))[:150], "start": args["start"], "minutes": length}
            result = "A calendar button is on the user's screen. They still have to save it."
        elif name == "start_timer" and user_spoke and not promise:
            actions["timer"] = True
            result = "A start button is on the user's screen. The timer has NOT started: ask them to press it."
        elif name == "set_callback":
            try:
                actions["callback_minutes"] = max(1, min(30, int(args.get("minutes", 10))))
                result = f"You will call back in {actions['callback_minutes']} minutes."
            except (TypeError, ValueError):
                result = "Not set: give a number of minutes."
        else:
            result = "Not allowed yet. Keep talking to the user."
        calls.append({"id": call.id, "type": "function",
                      "function": {"name": name, "arguments": call.function.arguments}})
        results.append({"role": "tool", "tool_call_id": call.id, "content": result})

    reply = (message.content or "").strip()
    if calls:  # ask for the spoken line now that the tools have run
        follow_up = messages + [{"role": "assistant", "content": None, "tool_calls": calls}] + results
        response = client.chat.completions(
            model=MODEL, messages=follow_up, tools=TOOLS, tool_choice="none", max_tokens=200
        )
        reply = (response.choices[0].message.content or "").strip()
    if promise and "callback_minutes" not in actions:  # it must hold even if the model forgot the tool
        actions["callback_minutes"] = promise
    return reply[:500], actions
