import asyncio
import json
import sys
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from . import provider
from .data import ROOT, db, dbpath, read, uid
from .policy import READS, SEARCH, TOPICS, classify, fallback, validate
from .retrieval import corpus


def offline_step(obs):
    if not obs:
        return [(name, {}, None) for name in READS]
    if SEARCH not in obs:
        return [(SEARCH, {"query": TOPICS[classify(obs)[0]][0]}, None)]
    return []


async def investigate(scope):
    start = time.perf_counter()
    with db() as c:
        _, revision = read(c, scope)
    mode, model = provider.config()
    version = corpus()[1]
    trace, obs, usage = [], {}, {}
    history = provider.messages()
    error = None
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "signaldesk.server"],
        cwd=str(ROOT),
        env={"SIGNAL_DB": dbpath(), "MCP_SCOPE": scope, "MCP_REVISION": revision},
    )

    async def loop(session):
        await session.initialize()
        tools = (await session.list_tools()).tools
        allowed = set(READS + [SEARCH])
        if {t.name for t in tools} != allowed:
            raise ValueError("MCP contract mismatch")
        spec = [
            dict(
                type="function",
                function=dict(
                    name=t.name, description=t.description, parameters=t.inputSchema
                ),
            )
            for t in tools
        ]

        async def run(name, args, call_id):
            t = time.perf_counter()
            result = await session.call_tool(name, args)
            if result.isError or not result.structuredContent:
                raise ValueError("MCP read failed")
            data = result.structuredContent
            if len(json.dumps(data)) > 4000:
                raise ValueError("Result limit")
            obs[name] = data
            trace.append(
                dict(
                    tool=name,
                    result=data,
                    ms=round((time.perf_counter() - t) * 1000, 2),
                )
            )
            msg = dict(role="tool", content=json.dumps(data))
            if mode == "openai":
                msg["tool_call_id"] = call_id
            else:
                msg["tool_name"] = name
            return msg

        for _ in range(6):
            calls, choice = (
                (offline_step(obs), None)
                if mode == "offline"
                else await provider.complete(mode, model, history, spec, usage)
            )
            if not calls:
                if set(obs) != set(READS + [SEARCH]) or (
                    mode != "offline" and choice is None
                ):
                    raise ValueError("Missing evidence")
                return validate(obs, choice)
            for name, args, _id in calls:
                if name not in allowed or (
                    name == SEARCH and not set(READS) <= obs.keys()
                ):
                    raise ValueError("Tool not available")
                if not isinstance(args, dict) or set(args) != (
                    {"query"} if name == SEARCH else set()
                ):
                    raise ValueError("Invalid arguments")
                allowed.remove(name)
            history.extend(await asyncio.gather(*(run(*call) for call in calls)))
        raise ValueError("Step limit")

    try:
        async with asyncio.timeout(15 if mode == "offline" else 75):
            async with (
                stdio_client(params) as streams,
                ClientSession(*streams) as session,
            ):
                decision = await loop(session)
    except Exception as exc:
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        error = (
            "Investigation timed out"
            if isinstance(exc, TimeoutError) or "Timeout" in type(exc).__name__
            else "Tool, provider or evidence validation failed"
        )
        decision = fallback(obs)
    run = dict(
        id=uid(),
        mode=mode,
        model=model,
        prompt=provider.PROMPT,
        corpus=version,
        trace=trace,
        decision=decision,
        error=error,
        ms=round((time.perf_counter() - start) * 1000, 1),
        tokens=usage or None,
        cost=provider.expense(usage),
    )
    with db(True) as c:
        if read(c, scope)[1] != revision or version != corpus()[1]:
            raise RuntimeError("Evidence changed. Run again.")
        c.execute(
            "INSERT INTO runs(id,scope,revision,body) VALUES(?,?,?,?)",
            (run["id"], scope, revision, json.dumps(run)),
        )
    return run
