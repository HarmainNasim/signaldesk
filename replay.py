"""Send one signed synthetic event twice to demonstrate idempotency."""

import hmac
import json
import os
import time

import httpx
from dotenv import load_dotenv

load_dotenv()
if not os.getenv("USAGE_SECRET"):
    raise SystemExit("Configure USAGE_SECRET in .env first.")
body = json.dumps(
    dict(id="demo-001", scope="northstar-1", date="2026-09-14", status=401, count=5),
    separators=(",", ":"),
).encode()
for _ in range(2):
    stamp = str(int(time.time()))
    sig = hmac.new(
        os.environ["USAGE_SECRET"].encode(), stamp.encode() + b"." + body, "sha256"
    ).hexdigest()
    response = httpx.post(
        "http://127.0.0.1:8000/webhooks/usage",
        content=body,
        headers={
            "X-Timestamp": stamp,
            "X-Signature": sig,
            "Content-Type": "application/json",
        },
        trust_env=False,
    )
    print(response.status_code, response.text)
    response.raise_for_status()
