"""One stdio process per investigation. Scope is bound by the parent, never the model."""

import os
import re
from datetime import date

from mcp.server.fastmcp import FastMCP

from .data import db, memory, metrics, read
from .retrieval import search

server = FastMCP("SignalDesk", log_level="ERROR")
SCOPE = os.environ["MCP_SCOPE"]
REVISION = os.environ["MCP_REVISION"]


def snapshot():
    with db() as c:
        a, v = read(c, SCOPE)
        if v != REVISION:
            raise ValueError("Evidence changed")
        return a, memory(c, SCOPE)


@server.tool()
def get_usage_breakdown() -> dict[str, object]:
    """Compare two seven-day windows, error telemetry and renewal trigger."""
    return dict(id="usage", **metrics(snapshot()[0]))


@server.tool()
def get_crm_context() -> dict[str, object]:
    """Read verified rotation, pause and contact fields. Raw notes are excluded."""
    crm = snapshot()[0]["crm"]
    return dict(
        id="crm",
        **{k: crm[k] for k in ("rotation", "pause_until", "contact", "recorded")},
        note_present=bool(crm["note"]),
    )


@server.tool()
def get_support_history() -> dict[str, object]:
    """Read dated support categories and status without message bodies."""
    records = []
    for ticket in snapshot()[0]["tickets"]:
        category = ticket.get("category")
        records.append(
            dict(
                id=ticket["id"]
                if re.fullmatch(r"SUP-[0-9]{1,8}", ticket["id"])
                else "withheld",
                opened=date.fromisoformat(ticket["opened"]).isoformat(),
                status="closed" if ticket["status"] == "closed" else "open",
                category=category
                if category in {"Authentication", "Service availability"}
                else "Other",
            )
        )
    return dict(id="support", tickets=records)


@server.tool()
def get_prior_decisions() -> dict[str, object]:
    """Read scoped decision history and open task metadata."""
    return dict(id="memory", **snapshot()[1])


@server.tool()
def search_playbooks(query: str) -> dict[str, object]:
    """Find policy sections by topic keywords. Cite exact section IDs."""
    if len(query) > 96:
        raise ValueError("Query too long")
    return dict(sections=search(query))


if __name__ == "__main__":
    server.run(transport="stdio")
