# SignalDesk technical reference

[Quick start](../README.md#quick-start) · [Review workflow](runbook.md) · [Pilot plan](pilot.md)

Run commands from the repository root after installing the Python dependencies. On Windows, use the virtual environment’s Python executable in place of `python`.

## VS Code

Open the repository root, which contains README.md and accept the recommended Microsoft Python and Python Debugger extensions. After creating the virtual environment, run **Python: Select Interpreter** in the Command Palette and choose the Python executable inside `.venv`. In **Run and Debug**, select **SignalDesk (offline demo)** and press F5. This profile forces offline mode and disables Slack. Stop any previous server on port 8000 first. The **SignalDesk (use .env)** profile uses the configured environment, which can enable external services.

Use **Terminal → Run Task… → SignalDesk: pre-publish checks** for lint and pytest. The separate **SignalDesk: refresh offline scorecard** task reruns the baseline comparison and rewrites the two offline reports. Review those changes before committing.

## Docker

```sh
docker build -t signaldesk .
docker run --rm -p 127.0.0.1:8000:8000 -v signaldesk-data:/data signaldesk
```

The container uses a non-root account and an offline configuration. Its loopback address is inside the container, so use the native setup for host-based Ollama. Docker was unavailable for verification on the development machine.

## Decision rules and limits

- **Detection.** Compare total successes in two full seven-day windows with integer arithmetic. A decline of at least 40% and a renewal in 0–45 days trigger review. Missing days or zero baseline preclude a percentage. Missing errors stay unknown. Failure rate is failed attempts divided by all attempts. Zero attempts have no defined rate.
- **Ranking.** Critical requires a trigger, at most 21 days remaining, at least a 50% drop and over 10% failures. Other triggers, data gaps and monitored accounts follow. ARR sorts each tier. The queue counts one active variant per account. ARR under review is the sum over triggers, with no estimate of churn probability, loss or savings.
- **Investigation.** A new official Python MCP SDK process is bound to a scope and revision by the parent. The client discovers the five tools. Independent reads may run together. The offline policy selects a search query from observations. In model modes the provider chooses tool calls, receives structured results, then proposes a typed JSON decision. No customer name, scenario label or case ID enters the policy. Prior open tasks take precedence.
- **Retrieval.** Seven Markdown files split into eight sections at second-level headings. FTS5 ranks up to three keyword matches with BM25. A content hash invalidates the persistent query cache and stale reviews. Retrieved excerpts enter the model conversation and the reviewer’s evidence. Offline mode uses constrained templates and requires the applicable retrieved section. Lexical search can miss paraphrases.
- **Validation.** The policy independently checks the proposed route, exact citations, signed change, owner, date, action, uncertainty and optional approved draft template. Citations establish provenance only. They cannot prove that rotation caused an outage. Unsupported proposals go to human review. Raw CRM prose and ticket bodies stay out of prompts and run traces. Webhook notes are discarded. Contact opt-out suppresses drafts even for technical cases.
- **Bounds.** At most five distinct tool calls, six decision turns, no automatic retries, 4,000 serialized characters per tool result, 24,000 per provider request, 800 generated tokens per turn, 20-second HTTP timeout and a 15-second offline or 75-second model investigation budget. Only sanitized tool results, concise decisions and telemetry persist. No private reasoning is requested.
- **Review.** Approval uses a SQLite write transaction, checks the latest run, revision, corpus and task state, then inserts one task and review. Replays return the prior decision. Rejection logs the decision without a task. Edits are limited to vetted internal follow-up instructions. A task remains open until demo reset. Any Slack failure occurs after commit.
- **Memory.** Each scope retains runs, model and prompt versions, source versions, traces, review logs and its own open task. Five recent decisions are visible to the next investigation. The demo clock drives business dates. Audit timestamps and signature freshness use real time.

## Read-only MCP contracts

| Tool | Input | Structured result |
| --- | --- | --- |
| `get_usage_breakdown` | none | Weekly counts, rates, delta, first 401 spike, trigger and renewal days |
| `get_crm_context` | none | Dated rotation, pause, contact permission and note presence |
| `get_support_history` | none | Validated ticket identifiers, dates, status and allowlisted categories |
| `get_prior_decisions` | none | Scoped open task metadata and recent dispositions |
| `search_playbooks` | `query`, up to 96 characters | Ranked section IDs, titles, excerpts and versions |

The client rejects scope parameters, duplicates, premature search and undiscovered tools. The server has no model-facing event, task, review or messaging tools. Each local MCP process shares the app’s filesystem privileges. Scope binding works at the application layer. Production tenants would also need infrastructure isolation.

## Signed usage replay

If needed, copy `.env.example` to `.env`. Generate a local secret with `python -c "import secrets; print(secrets.token_hex(32))"` and set `USAGE_SECRET` in that file. Restart the server on port 8000, then run `python replay.py` from another terminal using the same environment.

```http
POST /webhooks/usage HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
X-Timestamp: <current Unix seconds>
X-Signature: <lowercase hex HMAC-SHA256>

{"id":"demo-001","scope":"northstar-1","date":"2026-09-14","status":401,"count":5}
```

Sign the timestamp, a literal dot and the exact body bytes with the same secret. Clock tolerance is five minutes. A fresh replay adds five attempts once and returns `duplicate=false`, then `duplicate=true`. Reusing the ID with different bytes returns 409. The event must target an existing complete day. Accepted codes are 200, 401, 429 and 500. A new event invalidates pending approvals. Refresh to see the result. Reset to restore the original scenario.

## Optional integrations

If you do not already have a local `.env`, copy the example environment file with `cp .env.example .env` on macOS or `Copy-Item .env.example .env` in PowerShell. Edit locally and restart. Process variables take precedence. Never put keys in browser code, the repository or the demo notes.

**Offline** is the default. `SIGNAL_MODE=offline` runs the deterministic policy through the real MCP subprocess and retrieval engine. No provider or Slack request occurs with default settings.

**OpenAI** requires a funded API account. Set `SIGNAL_MODE=openai`, `OPENAI_MODEL=gpt-4.1-mini` and a private `OPENAI_API_KEY`. The backend calls Chat Completions with function definitions and `store=false`. Enabling this mode sends the scoped synthetic summaries and playbook content to OpenAI. See the [API quickstart](https://developers.openai.com/api/docs/quickstart), [function calling](https://developers.openai.com/api/docs/guides/function-calling) and [model capabilities](https://developers.openai.com/api/docs/models/gpt-4.1-mini).

**Ollama** requires a local tool-capable model. Install [Ollama](https://docs.ollama.com/quickstart), start the desktop app or `ollama serve`, and run `ollama pull qwen3`. Set `SIGNAL_MODE=ollama` and `OLLAMA_MODEL=qwen3`. The native app calls `http://127.0.0.1:11434/api/chat` with streaming and thinking disabled. Warm the model before a demo if startup is slow. Consult the [tool-calling examples](https://docs.ollama.com/capabilities/tool-calling) and [chat API](https://docs.ollama.com/api/chat).

Both modes show the configured model. Errors, timeouts and invalid answers produce explicit human review in the selected mode. Set `INPUT_USD_PER_MILLION` and `OUTPUT_USD_PER_MILLION` to your rates to estimate cost from reported counts. This is a simple estimate without discounts. Missing prices or counts display as unknown.

**Slack** defaults to a local preview. To enable a real internal message on approval, configure both `SLACK_ENABLED=true` and a private `SLACK_WEBHOOK` for an authorized internal channel. The adapter accepts only the Slack services URL prefix. It sends the account, internal task, owner and date. It never sends customer drafts. The integration tests use mocks.

## Evaluation and browser checks

Evaluation uses a temporary database with independent fixtures and disables Slack. It follows `SIGNAL_MODE`, so enabling a hosted model incurs requests. Reports are separate per mode. The baseline is the first offline run. A missing case, a failed case or a previously passing safety check that regresses causes a nonzero exit. Compare only within a mode.

Stop the regular server first for `python -m tests.smoke`. It launches an isolated app on port 8000 and runs the real replay script. For the full browser test, install Node.js and Chrome, run `npm install --no-save --package-lock=false playwright`, then `python -m tests.smoke --browser`. The test refreshes the screenshots in `docs/`. CI runs the offline Python suite and baseline check.

## Scope and trade-offs

SignalDesk runs locally for one reviewer. SQLite serializes writes and each investigation pays subprocess startup cost. It has no production identity system, CRM authorization, task-closing workflow, external scheduler or message delivery guarantee. A future review date is stored on the task. It does not launch a background job. Free-text notes are visible to the local reviewer, so keep them synthetic. See the [pilot plan](pilot.md) before connecting any real records.
