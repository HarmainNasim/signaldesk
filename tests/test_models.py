import json
from unittest.mock import AsyncMock

import httpx
import pytest

from signaldesk import app, provider
from signaldesk.agent import investigate
from signaldesk.policy import READS, SEARCH

from .evaluate import compare


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["ollama", "openai"])
@pytest.mark.parametrize(
    "tamper",
    ["", "invented", "metric", "draft", "scope", "too_early", "repeat", "timeout"],
)
async def test_tool_loop(mode, tamper, monkeypatch):
    monkeypatch.setenv("SIGNAL_MODE", mode)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-test")
    monkeypatch.setenv("INPUT_USD_PER_MILLION", "1")
    monkeypatch.setenv("OUTPUT_USD_PER_MILLION", "2")
    cloud = mode == "openai"
    requests = []

    async def post(self, url, json=None, **kwargs):
        import json as codec

        requests.append(json)
        assert "synthetic-test" not in str(json)
        assert len(json["tools"]) == 5 and json["stream"] is False
        assert url.endswith("/chat/completions" if cloud else "/api/chat")
        if tamper == "timeout":
            raise httpx.ReadTimeout("private-data")
        turn = len(requests)

        def call(name, args):
            return dict(
                id=name,
                type="function",
                function=dict(
                    name=name, arguments=codec.dumps(args) if cloud else args
                ),
            )

        if turn == 1 and tamper != "too_early":
            msg = dict(
                tool_calls=[
                    call(name, {"scope": "northstar-2"} if tamper == "scope" else {})
                    for name in reversed(READS)
                ]
            )
        elif turn == 2:
            assert len([m for m in json["messages"] if m["role"] == "tool"]) == 4
            msg = dict(
                tool_calls=[
                    call(READS[0], {})
                    if tamper == "repeat"
                    else call(SEARCH, {"query": "approved campaign pause"})
                ]
            )
        else:
            if turn == 3:
                assert "campaign#pause" in json["messages"][-1]["content"]
            proposal = dict(
                disposition="pause",
                uncertainty="documented",
                owner="Account owner",
                next_action="check_usage",
                review_date="2026-09-22",
                draft=None,
                change_pct=-78,
                evidence_ids=["usage", "support", "crm", "memory", "campaign#pause"],
            )
            if tamper == "invented":
                proposal["evidence_ids"][-1] = "never#retrieved"
            if tamper == "metric":
                proposal["change_pct"] = -68
            if tamper == "draft":
                proposal["draft"] = "safe_troubleshooting"
            msg = {"content": codec.dumps(proposal)}
        result = (
            {
                "choices": [{"message": msg}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2},
            }
            if cloud
            else {"message": msg, "prompt_eval_count": 10, "eval_count": 2}
        )
        return httpx.Response(200, json=result, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    run = await investigate("northstar-2")
    assert run["mode"] == mode and "private-data" not in json.dumps(run)
    if tamper:
        assert (
            run["error"]
            and run["decision"]["disposition"] == "review"
            and run["decision"]["draft"] is None
        )
        if tamper == "timeout":
            assert "timed out" in run["error"]
    else:
        assert not run["error"] and run["decision"]["disposition"] == "pause"
        assert run["tokens"] == dict(input=30, output=6) and run[
            "cost"
        ] == pytest.approx(0.000042)


@pytest.mark.asyncio
async def test_slack_explicit_only(monkeypatch):
    post = AsyncMock(
        return_value=httpx.Response(
            200, request=httpx.Request("POST", "https://example.test")
        )
    )
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    monkeypatch.setenv("SLACK_WEBHOOK", "https://hooks.slack.com/services/mock")
    assert await app.notify("example") == "preview"
    post.assert_not_called()
    monkeypatch.setenv("SLACK_ENABLED", "true")
    assert await app.notify("example") == "sent"
    post.assert_awaited_once()
    post.side_effect = httpx.ConnectError("offline")
    assert await app.notify("example") == "failed"


def test_comparison_flags_safety():
    def report(value):
        return dict(
            mode="offline", cases=[dict(name="unsafe draft", checks=dict(draft=value))]
        )

    assert compare(report(True), report(False)) == ["unsafe draft / draft"]
    with pytest.raises(ValueError):
        compare(report(True), {"mode": "ollama"})


def test_unknown_mode_rejected(monkeypatch):
    monkeypatch.setenv("SIGNAL_MODE", "unconfigured")
    with pytest.raises(ValueError):
        provider.config()
