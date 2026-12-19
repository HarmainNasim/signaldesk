# SignalDesk

[![Offline verification](https://github.com/HarmainNasim/signaldesk/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/HarmainNasim/signaldesk/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](requirements.txt)
[![MCP tools](https://img.shields.io/badge/MCP-5%20tools-29495D)](docs/reference.md#read-only-mcp-contracts)
[![Saved offline evaluation, 20 of 20 passed](https://img.shields.io/badge/Offline%20evaluation-20%2F20-00796F)](reports/offline.md)

**SignalDesk helps customer success teams decide what to do when API usage drops before a renewal.** It compares request volume with failures, checks account records and support tickets, then proposes a follow-up with an owner, a due date and links to the evidence.

Run locally with **11 synthetic accounts** and no API key. The default mode uses a deterministic policy with real Model Context Protocol (MCP) calls. OpenAI and Ollama are optional. A reviewer approves every task, and the app never contacts customers.

[Quick start](#quick-start) · [Evaluation results](#evaluation-results) · [Architecture](#architecture) · [Reviewer guide](docs/runbook.md) · [Technical reference](docs/reference.md)

![SignalDesk workbench showing Northstar Studio’s weekly API usage, failure trend and renewal date](docs/workbench.png)

## One usage drop, three decisions

Northstar Studio renews in **21 days** at **$24,000 in annual recurring revenue**. Successful API calls fell from 10,000 to 2,200 in a week. Did the customer stop trying, or did their requests stop working?

Select **Compare → Run all three**. The scenarios share the same customer, renewal date and 78% decline. Each investigation reads a different set of records and keeps its own decision history.

| Scenario | Evidence | Recommended action |
| --- | --- | --- |
| Failed integration | 10,000 attempts, 7,800 HTTP 401 errors and an open ticket. Errors spiked the day after a credential rotation. | Assign an integration specialist to verify the configuration. The timing suggests a link but cannot establish cause. |
| Planned pause | Attempts fell to 2,214 with only 14 failures. The CRM confirms a campaign pause through September 21. | Hold outreach and check usage on September 22. |
| Unknown cause | Successful calls are recorded, but attempts, error codes and an explanation from the owner are missing. | Ask the account owner to verify the change. Withhold the customer draft. |

![Three investigations showing the same decline alongside different evidence and follow-up actions](docs/comparison.png)

**Change the evidence.** Open the failed integration case, choose **Edit signals**, set **Approved pause through** to September 21, 2026, and save. The earlier approval is blocked. Run again to see the conflict between the pause and the authentication failures. Approve the internal task and rerun to see how the investigator avoids duplicate work.

## Evaluation results

The [offline scorecard](reports/offline.md) records a run of Policy v1.0 with prompt version `sd-1.0` on December 18, 2026. The [machine-readable report](reports/offline.json) includes each case’s expected route, observed route, cited section, individual checks and duration.

| Measure | Result | What it covers |
| --- | ---: | --- |
| [Automated tests](tests/) | **46 passed** | MCP client/server calls, evidence changes, approvals, signed event replay and provider adapters |
| [Synthetic evaluation cases](tests/cases.py) | **20/20 passed** | Routing, retrieved sources, citation validity, contact restrictions and duplicate prevention |
| Median offline investigation time | **198.3 ms** | Local elapsed time including MCP subprocess startup |

The cases include a 39.99% decline just below the trigger, a 40% decline on renewal day 45, conflicting signals, a malicious CRM note and a simulated provider timeout. The evaluation checks whether the policy takes the expected action. OpenAI, Ollama and Slack tests use mocked responses. These results do not measure live model performance or customer retention.

[GitHub Actions](.github/workflows/ci.yml) runs lint, pytest and a comparison against the [saved baseline](reports/baseline.json) on pushes and pull requests. The workflow badge shows current CI status. The evaluation badge summarizes the saved report.

## Quick start

Use Python 3.12 with SQLite FTS5. Run the commands from the repository root. The first start creates the database and seeds the accounts. FastAPI serves both the API and dashboard, so no frontend build is required.

**macOS or Linux**

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m signaldesk
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m signaldesk
```

Open [the local workbench](http://127.0.0.1:8000) and select **Run investigation**. Expand **Investigation timeline** to inspect the tool responses and timings. The demo clock is fixed at September 14, 2026. Use Ctrl+C to stop the server or append `--port 8010` to use a different port.

<details>
<summary>Reproduce the checks and manage local data</summary>

Run these commands in the activated environment with offline mode selected. In PowerShell, use `.\.venv\Scripts\python.exe` in place of `python`.

```sh
python -m ruff check .
python -m pytest -q
python -m tests.evaluate --compare reports/baseline.json
```

Evaluation uses a temporary database and refreshes the saved reports for the configured mode. A failed check or regression returns a nonzero exit code.

- `python -m signaldesk seed` initializes the local database.
- `python -m signaldesk reset` restores all synthetic accounts and clears their edits, events, investigations, tasks and reviews. Refresh the browser afterward.
- Set `SIGNAL_DB` to override the default `signaldesk.db` location.

</details>

[VS Code setup](docs/reference.md#vs-code) · [Docker](docs/reference.md#docker) · [Provider configuration](docs/reference.md#optional-integrations) · [Mobile screenshot](docs/mobile.png)

## Architecture

```text
Browser → FastAPI → Investigation orchestrator → Offline policy, OpenAI or Ollama
             │               │
             │               ├─ MCP over stdio → Account reads and playbook search
             │               └─ Pydantic and policy checks → Saved recommendation
             │
             ├─ Signed usage events → Signature and event ID checks → SQLite
             └─ Human approval → Revision check → Local task and review log
```

1. **Detect the change.** [Usage calculations](signaldesk/data.py) flag a decline of at least 40% across two full weeks when renewal is within 45 days. Incomplete windows and zero baselines are reported separately. The queue counts each account once.
2. **Gather evidence.** The [orchestrator](signaldesk/agent.py) discovers five read-only tools on a [scoped MCP server](signaldesk/server.py). It reads usage, CRM context, support history and prior decisions before searching for guidance.
3. **Retrieve guidance.** [SQLite FTS5 and BM25](signaldesk/retrieval.py) rank sections from seven [versioned playbooks](playbooks/). The investigator receives excerpts and source IDs. A content change invalidates the retrieval cache.
4. **Validate the recommendation.** In model mode, the provider selects calls and proposes a typed decision. [Server-side rules](signaldesk/policy.py) verify the cited records, numerical claims, owner, date and contact permissions. Missing evidence or unsupported output routes the case to a human.
5. **Record the decision.** The [review API](signaldesk/app.py) checks the latest evidence revision before writing a single task and audit entry. Rejection creates no task. An existing task suppresses duplicate work. Slack stays in preview mode unless explicitly enabled.

## Operating limits

SignalDesk is a single-user application for synthetic data. It stores follow-up dates locally and has no background scheduler, live CRM authorization or production identity management. Keep the server on loopback. The [pilot plan](docs/pilot.md) covers access control, privacy, monitoring and rollback before a live rollout.

[Tool contracts](docs/reference.md#read-only-mcp-contracts) · [Signed webhook example](docs/reference.md#signed-usage-replay) · [Decision rules and limits](docs/reference.md#decision-rules-and-limits)
