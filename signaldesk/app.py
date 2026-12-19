import hashlib
import hmac
import json
import os
import time
from contextlib import asynccontextmanager
from datetime import date
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .agent import investigate
from .data import ROOT, day, db, initialize, memory, metrics, read, save, uid
from .provider import config
from .retrieval import corpus


@asynccontextmanager
async def lifespan(app):
    config()
    initialize()
    yield


app = FastAPI(title="SignalDesk", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost", "testserver", "[::1]"],
)
app.mount("/static", StaticFiles(directory=ROOT / "signaldesk/static"), name="static")


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method != "GET" and request.headers.get("origin") not in (
        None,
        str(request.base_url).rstrip("/"),
    ):
        return JSONResponse({"detail": "Cross-origin request refused"}, 403)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(KeyError)
async def missing(request, exc):
    return JSONResponse({"detail": "Record not found"}, 404)


@app.exception_handler(RequestValidationError)
async def bad_input(request, exc):
    return JSONResponse(
        {"detail": "Invalid input. Check the dates and selected fields."}, 422
    )


@app.get("/")
def index():
    return FileResponse(ROOT / "signaldesk/static/index.html")


def slack_enabled():
    return os.getenv("SLACK_ENABLED") == "true" and os.getenv(
        "SLACK_WEBHOOK", ""
    ).startswith("https://hooks.slack.com/services/")


@app.get("/api/desk")
def desk():
    items = []
    current_corpus = corpus()[1]
    mode, model = config()
    with db() as c:
        for row in c.execute("SELECT * FROM accounts ORDER BY rowid"):
            a = json.loads(row["body"])
            scope = row["scope"]
            run = c.execute(
                "SELECT * FROM runs WHERE scope=? ORDER BY rowid DESC LIMIT 1", (scope,)
            ).fetchone()
            latest = None
            if run:
                latest = json.loads(run["body"])
                latest.update(
                    status=run["status"],
                    stale=run["revision"] != row["revision"]
                    or latest["corpus"] != current_corpus,
                )
                if (
                    latest["stale"]
                    or run["status"] != "pending"
                    or not a["crm"]["contact"]
                ):
                    latest["decision"]["draft"] = None
            task = c.execute("SELECT * FROM tasks WHERE scope=?", (scope,)).fetchone()
            items.append(
                dict(
                    scope=scope,
                    account=row["account"],
                    label=row["label"],
                    revision=row["revision"],
                    **a,
                    metrics=metrics(a),
                    last=latest,
                    task=dict(task) if task else None,
                    history=memory(c, scope)["history"],
                )
            )
    return dict(
        items=items,
        today=day(),
        mode=mode,
        model=model,
        slack=slack_enabled(),
        edits=EDITS,
    )


@app.post("/api/run/{scope}")
async def run(scope: str):
    try:
        return await investigate(scope)
    except RuntimeError as e:
        raise HTTPException(409, "Evidence changed. Refresh and run again.") from e


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Signals(Strict):
    revision: str
    rotation: date | None
    pause_until: date | None
    contact: bool
    note: str = Field(max_length=350)


@app.put("/api/signals/{scope}")
def edit(scope: str, signals: Signals):
    with db(True) as c:
        a, v = read(c, scope)
        if signals.revision != v:
            raise HTTPException(409, "Evidence changed. Refresh and retry.")
        a["crm"].update(signals.model_dump(mode="json", exclude={"revision"}))
        save(c, scope, a)
    return {"updated": True}


EDITS = [
    "",
    "Include a redacted diagnostic summary.",
    "Confirm the findings with the account owner.",
    "Record the outcome in the weekly review.",
]


class Review(Strict):
    decision: Literal["approved", "rejected"]
    edit: int = Field(default=0, ge=0, le=len(EDITS) - 1)


async def notify(text):
    if not slack_enabled():
        return "preview"
    try:
        async with httpx.AsyncClient(timeout=4, trust_env=False) as client:
            resp = await client.post(os.environ["SLACK_WEBHOOK"], json={"text": text})
            resp.raise_for_status()
        return "sent"
    except httpx.HTTPError:
        return "failed"


@app.post("/api/review/{run_id}")
async def review(run_id: str, request: Review):
    approve = request.decision == "approved"
    with db(True) as c:
        row = c.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise KeyError()
        scope = row["scope"]
        a, v = read(c, scope)
        r = json.loads(row["body"])
        d = r["decision"]
        if row["status"] == request.decision:
            return dict(status=request.decision, repeated=True)
        if row["status"] != "pending":
            raise HTTPException(409, "Review already closed.")
        if approve:
            if (
                row["revision"] != v
                or r["corpus"] != corpus()[1]
                or c.execute(
                    "SELECT id FROM runs WHERE scope=? ORDER BY rowid DESC LIMIT 1",
                    (scope,),
                ).fetchone()[0]
                != run_id
            ):
                raise HTTPException(
                    409, "Evidence or recommendation changed. Run again."
                )
            if d["disposition"] == "duplicate" or memory(c, scope)["open_task"]:
                raise HTTPException(409, "Task already exists.")
            action = (d["action"] + " " + EDITS[request.edit]).strip()
            c.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?)",
                (scope, run_id, d["owner"], action, d["review_date"], d["priority"]),
            )
            c.execute("UPDATE accounts SET revision=? WHERE scope=?", (uid(), scope))
        else:
            action = None
        c.execute(
            "INSERT INTO reviews(run,decision,action) VALUES(?,?,?)",
            (run_id, request.decision, action),
        )
        c.execute("UPDATE runs SET status=? WHERE id=?", (request.decision, run_id))
    slack = (
        await notify(f"{a['name']} · {d['owner']} · {action} Due {d['review_date']}.")
        if approve
        else None
    )
    return dict(status=request.decision, slack=slack)


@app.post("/api/reset")
def reset():
    initialize(reset=True)
    return dict(reset=True)


@app.get("/api/evaluation/{mode}")
def evaluation(mode: Literal["offline", "openai", "ollama"]):
    path = ROOT / "reports" / f"{mode}.json"
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else None


class Event(Strict):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")
    scope: str = Field(pattern=r"^[a-z0-9-]{1,50}$")
    date: date
    status: Literal[200, 401, 429, 500]
    count: int = Field(strict=True, gt=0, le=100000)
    note: str = Field(default="", max_length=300)


@app.post("/webhooks/usage")
async def webhook(request: Request):
    secret = os.getenv("USAGE_SECRET", "")
    if not secret:
        raise HTTPException(503, "Set USAGE_SECRET to enable replay.")
    stamp = request.headers.get("x-timestamp", "")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 4096:
            raise HTTPException(413)
        raw.extend(chunk)
    raw = bytes(raw)
    if (
        not stamp.isascii()
        or not stamp.isdigit()
        or len(stamp) > 12
        or abs(time.time() - int(stamp)) > 300
    ):
        raise HTTPException(401, "Expired timestamp")
    signature = hmac.new(
        secret.encode(), stamp.encode() + b"." + raw, "sha256"
    ).hexdigest()
    if not hmac.compare_digest(
        signature.encode(), request.headers.get("x-signature", "").encode()
    ):
        raise HTTPException(401, "Invalid signature")
    try:
        event = Event.model_validate_json(raw)
    except ValidationError:
        raise HTTPException(422, "Invalid usage event") from None
    digest = hashlib.sha256(raw).hexdigest()
    with db(True) as c:
        seen = c.execute("SELECT digest FROM events WHERE id=?", (event.id,)).fetchone()
        if seen:
            if seen[0] != digest:
                raise HTTPException(409, "Event ID reused with different payload.")
            return dict(duplicate=True)
        a, _ = read(c, event.scope)
        target = next(
            (r for r in a["usage"] if r["date"] == event.date.isoformat()), None
        )
        if target is None or target["attempts"] is None:
            raise HTTPException(422, "No complete daily record.")
        target["attempts"] += event.count
        if event.status == 200:
            target["success"] += event.count
        else:
            key = str(event.status)
            target["errors"][key] = target["errors"].get(key, 0) + event.count
        c.execute("INSERT INTO events VALUES(?,?,?)", (event.id, event.scope, digest))
        save(c, event.scope, a)
    return dict(duplicate=False)
