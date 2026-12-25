"""Ring the user even after the tab is closed, using Web Push.

A background thread sends a push when a call is due. The browser must still be running.
"""

import base64
import json
import logging
import os
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from cryptography.hazmat.primitives import serialization
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from py_vapid import Vapid01
from pywebpush import WebPushException, webpush

KEY_FILE = Path(__file__).parent / "vapid_private.pem"
MAX_JOBS = 50
MAX_CALLS = 720  # all day at one a minute
# Only real browser push services, so the server cannot be made to call other addresses.
PUSH_HOSTS = ("fcm.googleapis.com", "push.services.mozilla.com", "notify.windows.com", "web.push.apple.com")

log = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/api/push")
jobs: dict[str, dict] = {}
lock = threading.Lock()


def load_key() -> Vapid01:
    pem = os.environ.get("VAPID_PRIVATE_KEY", "").replace("\\n", "\n").encode()
    if pem:
        return Vapid01.from_pem(pem)
    if not KEY_FILE.exists():
        key = Vapid01()
        key.generate_keys()
        key.save_key(str(KEY_FILE))
    return Vapid01.from_pem(KEY_FILE.read_bytes())


vapid = load_key()


class Schedule(BaseModel):
    subscription: dict
    seconds: float = Field(ge=20, le=3600)
    fresh: bool = False  # a new task resets the count of calls
    every: float = Field(60, ge=20, le=3600)  # gap between later calls


class Stop(BaseModel):
    endpoint: str = Field(max_length=1000)


def allowed(endpoint: str) -> bool:
    url = urlparse(endpoint)
    host = url.hostname or ""
    return url.scheme == "https" and any(host == h or host.endswith("." + h) for h in PUSH_HOSTS)


@router.get("/key")
def public_key():
    raw = vapid.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return {"key": base64.urlsafe_b64encode(raw).decode().rstrip("=")}


@router.post("/schedule")
def schedule(body: Schedule):
    endpoint = str(body.subscription.get("endpoint", ""))
    if len(endpoint) > 1000 or not allowed(endpoint):
        raise HTTPException(400, "Unknown push service")
    with lock:
        if endpoint not in jobs and len(jobs) >= MAX_JOBS:
            raise HTTPException(429, "Too many reminders right now")
        sent = 0 if body.fresh else jobs.get(endpoint, {}).get("sent", 0)
        jobs[endpoint] = {"subscription": body.subscription, "every": body.every,
                          "due": time.time() + body.seconds, "sent": sent}
    return {"ok": True}


@router.post("/stop")
def stop(body: Stop):
    with lock:
        jobs.pop(body.endpoint, None)
    return {"ok": True}


def send_due():
    now = time.time()
    with lock:
        due = [(endpoint, job) for endpoint, job in jobs.items() if job["due"] <= now]
        for endpoint, job in due:
            job["sent"] += 1
            job["due"] = now + job["every"]
            if job["sent"] >= MAX_CALLS:
                jobs.pop(endpoint, None)
    for endpoint, job in due:
        try:
            log.info("sending a call push to %s", urlparse(endpoint).hostname)
            webpush(job["subscription"], data=json.dumps({"call": True}), vapid_private_key=vapid,
                    vapid_claims={"sub": "mailto:noreply@example.com"}, ttl=120, timeout=10,
                    headers={"Urgency": "high"})
        except WebPushException as error:
            log.warning("push failed: %s", error)
            if error.response is not None and error.response.status_code in (404, 410):
                with lock:
                    jobs.pop(endpoint, None)
        except Exception as error:  # keep the thread alive whatever the push service does
            log.warning("push failed: %s", error)


def _loop():
    while True:
        time.sleep(5)
        send_due()


threading.Thread(target=_loop, daemon=True).start()
