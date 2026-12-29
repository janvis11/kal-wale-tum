"""Dub the demo video into another Indian language with Sarvam Dubbing (Content Studio).

    python dub.py ta-IN

Saves static/demo-<language>.mp4. Billed per second of video, so run it once per language.
"""

import os
import sys
import time
from pathlib import Path

import httpx
from pydantic import ValidationError
from sarvamai import SarvamAI

ROOT = Path(__file__).parent


def api_key() -> str:
    if os.environ.get("SARVAM_API_KEY"):
        return os.environ["SARVAM_API_KEY"]
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "SARVAM_API_KEY":
            return value.strip().strip('"')
    sys.exit("Set SARVAM_API_KEY in .env first")


def main(target: str) -> None:
    client = SarvamAI(api_subscription_key=api_key())
    job = client.dubbing.create(
        source_language_code="auto", target_language_codes=[target],
        export_options=["video"], voice_cloning=True, job_name=f"demo-{target}",
    ).data
    client.dubbing.upload(job.upload_url, str(ROOT / "static" / "demo.mp4"), content_type="video/mp4")
    print("job", job.job_id, flush=True)
    try:
        client.dubbing.start(job_id=job.job_id)
    except ValidationError:
        pass  # sarvamai 0.1.52 cannot parse the start reply, but the job has started

    for _ in range(180):
        exports = client.dubbing.get_export_status(job_id=job.job_id, limit=100).data.exports or []
        done = [e for e in exports if e.status == "completed" and e.download_url and not e.is_stale]
        if done:
            out = ROOT / "static" / f"demo-{target[:2]}.mp4"
            out.write_bytes(httpx.get(done[0].download_url, timeout=600).raise_for_status().content)
            print("saved", out.name, out.stat().st_size)
            return
        live = client.dubbing.get_live_status(job_id=job.job_id).data
        print(live.status, live.progress, flush=True)
        if live.status in ("failed", "deleted"):
            sys.exit(f"Dubbing failed: {getattr(live, 'error_message', '')}")
        time.sleep(10)
    sys.exit("Dubbing took too long")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ta-IN")
