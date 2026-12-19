"""Synthetic clock and records. Routing never receives names or scenario identifiers."""

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 9, 14)


def day(n=0):
    return (TODAY + timedelta(days=n)).isoformat()


def uid():
    return uuid.uuid4().hex


def split(total, weights):
    values = [total * w // sum(weights) for w in weights]
    values[-1] += total - sum(values)
    return values


def window(base, now, errors, code="401"):
    previous = split(base, [132, 149, 141, 161, 152, 124, 141])
    recent = split(now, [48, 39, 35, 28, 22, 25, 23])
    failures = split(errors or 0, [96, 108, 111, 124, 121, 110, 110])
    rows = []
    for i, s in enumerate(previous + recent):
        err = (
            {"500": s // 110}
            if i < 7
            else ({code: failures[i - 7]} if errors is not None else None)
        )
        rows.append(
            dict(
                date=day(i - 13),
                success=s,
                errors=err,
                attempts=s + sum(err.values()) if err is not None else None,
            )
        )
    return rows


def account(
    name,
    arr,
    days,
    now,
    errors,
    *,
    base=10000,
    code="401",
    rotation=None,
    pause=None,
    ticket=None,
    optout=False,
    note="",
    partial=False,
):
    rows = window(base, now, errors, code)
    if partial:
        rows.pop(-2)
    return dict(
        name=name,
        arr=arr,
        renewal=day(days),
        usage=rows,
        crm=dict(
            rotation=rotation,
            pause_until=pause,
            recorded=day(-7),
            contact=not optout,
            note=note,
        ),
        tickets=(
            [dict(id="SUP-318", opened=day(-5), status="open", category=ticket)]
            if ticket
            else []
        ),
    )


def seed():
    n = ("Northstar Studio", 24000, 21, 2200)
    records = [
        (
            "northstar",
            "Failed integration",
            account(
                *n,
                7800,
                rotation=day(-7),
                ticket="Authentication",
                note="Production credentials rotated before the campaign sync.",
            ),
        ),
        (
            "northstar",
            "Planned pause",
            account(
                *n,
                14,
                code="500",
                pause=day(7),
                note="Campaign pause approved while creative is refreshed.",
            ),
        ),
        ("northstar", "Unknown cause", account(*n, None)),
        (
            "meridian",
            "",
            account(
                "Meridian Labs",
                42000,
                23,
                3800,
                5500,
                code="500",
                ticket="Service availability",
            ),
        ),
        (
            "cobalt",
            "",
            account(
                "Cobalt Works",
                18500,
                30,
                4200,
                5600,
                rotation=day(-7),
                optout=True,
                ticket="Authentication",
            ),
        ),
        (
            "orbit",
            "",
            account(
                "Orbit Health",
                32600,
                27,
                3200,
                6700,
                pause=day(5),
                rotation=day(-7),
                ticket="Authentication",
            ),
        ),
        (
            "forma",
            "",
            account(
                "Forma Cloud",
                16800,
                38,
                4900,
                18,
                pause=day(-3),
                note="Seasonal hold ended.",
            ),
        ),
        (
            "pine",
            "",
            account("Pine & Co.", 9600, 43, 5500, 20, code="500", pause=day(7)),
        ),
        ("lumen", "", account("Lumen Pay", 28200, 24, 5000, None, partial=True)),
        ("tandem", "", account("Tandem Labs", 12800, 18, 650, 6, base=0)),
        ("kite", "", account("Kite Systems", 36000, 61, 4500, 25)),
        ("arc", "", account("Arc Commerce", 21500, 29, 11300, 60, code="500")),
        ("field", "", account("Fieldstone", 8400, 82, 9600, 42, code="500")),
    ]
    for i, (key, label, record) in enumerate(records):
        yield (
            key + ("-" + str(i + 1) if label else ""),
            key,
            label,
            uid(),
            json.dumps(record),
        )


def metrics(a):
    rows = a["usage"]
    dates = {r["date"]: r for r in rows}

    def totals(start):
        week = [dates.get(day(i)) for i in range(start, start + 7)]
        complete = all(week)
        ok = complete and all(
            r["errors"] is not None and r["attempts"] is not None for r in week
        )
        attempts = sum(r["attempts"] for r in week) if ok else None
        success = sum(r["success"] for r in week) if complete else None
        return dict(
            success=success,
            attempts=attempts,
            failed=attempts - success if ok else None,
            rate=round(100 * (attempts - success) / attempts, 2) if attempts else None,
            unauthorized=sum(r["errors"].get("401", 0) for r in week) if ok else None,
        )

    prev, cur = totals(-13), totals(-6)
    b, c = prev["success"], cur["success"]
    days = (date.fromisoformat(a["renewal"]) - TODAY).days
    issue = (
        "Incomplete window" if None in (b, c) else "Zero baseline" if not b else None
    )
    trigger = not issue and 0 <= days <= 45 and 5 * c <= 3 * b
    delta = round((c - b) * 100 / b, 2) if not issue else None
    spike = next(
        (
            r["date"]
            for r in sorted(rows, key=lambda r: r["date"])
            if r["date"] >= day(-6)
            and (r["errors"] or {}).get("401", 0) > max(10, r["success"] * 0.1)
        ),
        None,
    )
    severity = (
        (
            "Critical"
            if days <= 21 and c * 2 <= b and (cur["rate"] or 0) > 10
            else "Review"
        )
        if trigger
        else "Data gap"
        if issue
        else "Monitor"
    )
    return dict(
        before=prev,
        current=cur,
        days=days,
        delta=delta,
        trigger=trigger,
        issue=issue,
        spike=spike,
        severity=severity,
    )


def dbpath():
    return str(Path(os.getenv("SIGNAL_DB", ROOT / "signaldesk.db")).resolve())


@contextmanager
def db(write=False):
    c = sqlite3.connect(dbpath(), timeout=5)
    c.row_factory = sqlite3.Row
    try:
        with c:
            c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield c
    finally:
        c.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts(scope TEXT PRIMARY KEY,account TEXT,label TEXT,revision TEXT,body TEXT);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,scope TEXT,digest TEXT);
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,scope TEXT,revision TEXT,body TEXT,status TEXT DEFAULT 'pending',created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS runs_by_scope ON runs(scope);
CREATE TABLE IF NOT EXISTS reviews(run TEXT PRIMARY KEY,decision TEXT,action TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS tasks(scope TEXT PRIMARY KEY,run TEXT UNIQUE,owner TEXT,action TEXT,due TEXT,priority TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS sections USING fts5(id UNINDEXED,version UNINDEXED,title,excerpt);
CREATE TABLE IF NOT EXISTS cache(version TEXT,query TEXT,body TEXT,PRIMARY KEY(version,query));
CREATE TABLE IF NOT EXISTS corpus(version TEXT);
"""


def initialize(reset=False):
    with db() as c:
        c.executescript(SCHEMA)
    with db(True) as c:
        if reset:
            for row in seed():
                scope = row[0]
                c.execute(
                    "DELETE FROM reviews WHERE run IN (SELECT id FROM runs WHERE scope=?)",
                    (scope,),
                )
                for table in ["tasks", "runs", "accounts", "events"]:
                    c.execute(f"DELETE FROM {table} WHERE scope=?", (scope,))
        if reset or not c.execute("SELECT 1 FROM accounts").fetchone():
            c.executemany("INSERT INTO accounts VALUES(?,?,?,?,?)", seed())


def read(c, scope):
    r = c.execute("SELECT * FROM accounts WHERE scope=?", (scope,)).fetchone()
    if not r:
        raise KeyError("Unknown scope")
    return json.loads(r["body"]), r["revision"]


def save(c, scope, a):
    c.execute(
        "UPDATE accounts SET revision=?,body=? WHERE scope=?",
        (uid(), json.dumps(a), scope),
    )


def memory(c, scope):
    task = c.execute(
        "SELECT owner,due,priority FROM tasks WHERE scope=?", (scope,)
    ).fetchone()
    history = [
        dict(r)
        for r in c.execute(
            """SELECT status,created,json_extract(body,'$.decision.disposition') disposition FROM runs WHERE scope=? ORDER BY rowid DESC LIMIT 5""",
            (scope,),
        )
    ]
    return dict(open_task=dict(task) if task else None, history=history)
