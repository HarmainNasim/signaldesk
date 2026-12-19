"""Only grounded structured choices may reach a reviewer. No generated free text."""

from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .data import day

READS = [
    "get_usage_breakdown",
    "get_crm_context",
    "get_support_history",
    "get_prior_decisions",
]
SEARCH = "search_playbooks"
TOPICS = {
    "technical": ("authentication rotation", "auth#rotation"),
    "pause": ("approved campaign pause", "campaign#pause"),
    "review": ("missing telemetry", "gaps#missing"),
    "conflict": ("conflicting evidence", "reconcile#conflict"),
    "monitor": ("routine monitoring", "normal#monitor"),
    "duplicate": ("duplicate prevention", "limits#duplicate"),
    "support": ("unresolved incident", "support#incident"),
}
DRAFT = "We noticed an increase in authentication errors. Could your team verify that the integration picked up the latest configuration? Please don’t send credentials or tokens. A timestamp and a redacted request ID would help us investigate."


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    disposition: Literal[
        "technical", "pause", "review", "conflict", "monitor", "duplicate", "support"
    ]
    evidence_ids: list[str] = Field(min_length=5, max_length=8)
    uncertainty: Literal[
        "timing_only",
        "documented",
        "unknown",
        "conflicting",
        "no_trigger",
        "open_task",
        "unresolved",
    ]
    owner: Literal[
        "Integration specialist", "Account owner", "Support", "Existing owner"
    ]
    next_action: Literal[
        "investigate",
        "check_usage",
        "ask_owner",
        "reconcile",
        "monitor",
        "follow_task",
        "verify_incident",
    ]
    review_date: str
    draft: Literal["safe_troubleshooting"] | None
    change_pct: float | None


def classify(obs):
    u, crm, s, m = [obs[k] for k in READS]
    b, c = u["before"], u["current"]
    if m["open_task"]:
        return (
            "duplicate",
            "An existing task already covers this account. Further outreach is suppressed.",
        )
    if u["issue"]:
        return "review", u["issue"] + ". A reliable change cannot be calculated."
    if not u["trigger"]:
        return "monitor", "The decline or renewal date is outside the review threshold."
    if None in (b["attempts"], c["attempts"], b["rate"], c["rate"]):
        return (
            "review",
            "Request attempts or error rates are unavailable. The account record cannot explain the drop on its own.",
        )
    active = crm["pause_until"] and crm["recorded"] <= day() <= crm["pause_until"]
    incident = any(t["status"] == "open" for t in s["tickets"])
    falling = c["attempts"] <= b["attempts"] * 0.65
    if active:
        if incident or not falling or max(b["rate"], c["rate"]) > 3:
            return (
                "conflict",
                "The approved pause conflicts with request volume, errors or an unresolved ticket. Confirm both records internally.",
            )
        return (
            "pause",
            "Attempts fell alongside successes and errors stayed low. The documented campaign pause covers this window. Suppress outreach.",
        )
    if (
        crm["rotation"]
        and u["spike"]
        and day(-8) <= crm["rotation"] < u["spike"]
        and c["unauthorized"] > max(10, b["unauthorized"] * 3)
        and c["unauthorized"] >= c["attempts"] * 0.15
        and 0.85 * b["attempts"] <= c["attempts"] <= 1.15 * b["attempts"]
        and c["rate"] > b["rate"] + 10
    ):
        return (
            "technical",
            "Attempts stayed near baseline and HTTP 401 errors spiked after credential rotation. "
            + (
                "Support has an open authentication ticket. "
                if any(
                    t["category"] == "Authentication" and t["status"] == "open"
                    for t in s["tickets"]
                )
                else ""
            )
            + "The timing suggests a link but does not establish causation.",
        )
    if incident:
        return (
            "support",
            "An open ticket needs follow-up. The evidence does not establish the cause of the decline.",
        )
    return "review", (
        "The documented pause has expired. "
        if crm["pause_until"] and crm["pause_until"] < day()
        else ""
    ) + "No verified explanation matches this decline. Confirm the change internally."


ACTIONS = {
    "technical": (
        "timing_only",
        "Integration specialist",
        "investigate",
        "Compare the rotation and first failed request with support history. Verify the deployed configuration and retry safely.",
    ),
    "pause": (
        "documented",
        "Account owner",
        "check_usage",
        "Check whether successful calls recover after the approved pause. Keep outreach on hold.",
    ),
    "review": (
        "unknown",
        "Account owner",
        "ask_owner",
        "Ask the owner, “Was the traffic drop planned, and where can we verify request and error counts?”",
    ),
    "conflict": (
        "conflicting",
        "Account owner",
        "reconcile",
        "Reconcile the pause with support and telemetry before taking further action.",
    ),
    "monitor": (
        "no_trigger",
        "Account owner",
        "monitor",
        "Check the next weekly usage window.",
    ),
    "duplicate": (
        "open_task",
        "Existing owner",
        "follow_task",
        "Follow the existing task. Do not create another task or draft.",
    ),
    "support": (
        "unresolved",
        "Support",
        "verify_incident",
        "Verify incident status and impact with support before contacting the customer.",
    ),
}


def grounded_choice(obs):
    route, reason = classify(obs)
    crm = obs[READS[1]]
    due = day(7 if route == "monitor" else 1)
    if route == "pause":
        due = (date.fromisoformat(crm["pause_until"]) + timedelta(days=1)).isoformat()
    if route == "duplicate":
        due = obs[READS[3]]["open_task"]["due"]
    draft = "safe_troubleshooting" if route == "technical" and crm["contact"] else None
    uncertainty, owner, action, _ = ACTIONS[route]
    return Choice(
        disposition=route,
        evidence_ids=[obs[k]["id"] for k in READS] + [TOPICS[route][1]],
        uncertainty=uncertainty,
        owner=owner,
        next_action=action,
        review_date=due,
        draft=draft,
        change_pct=obs[READS[0]]["delta"],
    ), reason


def validate(obs, candidate=None):
    safe, reason = grounded_choice(obs)
    proposal = safe if candidate is None else Choice.model_validate(candidate)
    retrieved = {obs[k]["id"] for k in READS} | {
        r["id"] for r in obs[SEARCH]["sections"]
    }
    if not set(proposal.evidence_ids) <= retrieved:
        raise ValueError("Unretrieved citation")
    proposal.evidence_ids.sort()
    safe.evidence_ids.sort()
    if safe != proposal:
        raise ValueError("Unsupported claim or action")
    if not obs[READS[1]]["contact"]:
        reason += " Contact is disabled for this account."
    decision = render(proposal, reason)
    section = next(
        s for s in obs[SEARCH]["sections"] if s["id"] in proposal.evidence_ids
    )
    decision["guidance"] = section["excerpt"]
    return decision


def render(choice, reason):
    d = choice.model_dump()
    d.update(
        reason=reason,
        action=ACTIONS[choice.disposition][-1],
        draft=DRAFT if choice.draft else None,
        priority="High" if choice.disposition == "technical" else "Normal",
    )
    return d


class ReviewFallback(Choice):
    """A manual check can have fewer citations if a provider or read failed."""

    evidence_ids: list[str] = Field(max_length=4)


def fallback(obs):
    return render(
        ReviewFallback(
            disposition="review",
            evidence_ids=[obs[k]["id"] for k in READS if k in obs],
            uncertainty="unknown",
            owner="Account owner",
            next_action="ask_owner",
            review_date=day(1),
            draft=None,
            change_pct=None,
        ),
        "Investigation incomplete. Verify source records manually before taking action.",
    )
