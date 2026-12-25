"""Does the cloned voice sound like you? Usage: python clone_test.py my_voice.mp3"""

import base64
import os
import sys
from pathlib import Path

from sarvamai import SarvamAI

env_file = Path(__file__).with_name(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))

if not os.environ.get("SARVAM_API_KEY"):
    raise SystemExit("SARVAM_API_KEY is empty. Paste your key into .env")
if len(sys.argv) < 2 or not Path(sys.argv[1]).is_file():
    raise SystemExit("Give the path of your recording (10 to 15 seconds, mp3 or wav).")

LINE = (
    "Hello! सुनो, मैं तुम ही हूँ, thirty first December से call कर रही हूँ। "
    "वो task आज भी pending है ना? Come on, बस ten minutes दो, right now."
)

client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

# What was said in the recording helps the clone match it.
with open(sys.argv[1], "rb") as recording:
    heard = client.speech_to_text.transcribe(file=recording, model="saaras:v4", mode="codemix")
print(f"Heard: {heard.transcript}")

with open(sys.argv[1], "rb") as recording:
    result = client.voice_cloning.convert(
        text=LINE,
        ref_audio=recording,
        ref_text=heard.transcript,
        speech_sample_rate=48000,
        remove_background_noise="--denoise" in sys.argv,
        language_code="hi-IN",
        output_audio_codec="wav",
    )

output = Path(__file__).with_name(("future_me_denoised.wav" if "--denoise" in sys.argv else "future_me.wav"))
output.write_bytes(base64.b64decode(result.audio_b64))
print(f"Saved {output}")
