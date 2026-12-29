"""Rules that must hold whatever the model says. No API key or network needed.

    python -m unittest discover tests
"""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Obj

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent  # noqa: E402


def fake(*calls, reply="ok"):
    """A client that answers with these tool calls, then with a spoken line."""
    tool_calls = [Obj(id=str(i), function=Obj(name=name, arguments=json.dumps(args))) for i, (name, args) in enumerate(calls)]
    answers = [Obj(content=None, tool_calls=tool_calls), Obj(content=reply, tool_calls=None)]
    return Obj(chat=Obj(completions=lambda **_: Obj(choices=[Obj(message=answers.pop(0))])))


def turn(said, *calls, spoke=True):
    return agent.run(fake(*calls), [{"role": "user", "content": said}], first_turn=False, user_spoke=spoke)[1]


class Promises(unittest.TestCase):
    def test_named_minutes_are_heard(self):
        self.assertEqual(agent.promised_minutes("haan karti hu 5 min mein"), 5)
        self.assertEqual(agent.promised_minutes("दस मिनट में"), 10)
        self.assertIsNone(agent.promised_minutes("kal karungi"))

    def test_a_promise_is_a_callback_not_a_timer(self):
        self.assertEqual(turn("5 minute में करती हूँ", ("start_timer", {"step": "mail"})), {"callback_minutes": 5})


class Sending(unittest.TestCase):
    def test_subject_is_not_repeated_in_the_message(self):
        actions = turn("bhej do", ("prepare_send", {"channel": "email", "subject": "Late report", "message": "Subject: Late report\nDear Sir"}))
        self.assertEqual(actions["send"]["message"], "Dear Sir")


if __name__ == "__main__":
    unittest.main()
