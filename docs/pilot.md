# Pilot plan

This plan describes work required before a real rollout. The current application is a local synthetic demonstration.

## Entry conditions

| Accountable owner | Required control | Evidence before enabling the pilot |
| --- | --- | --- |
| Security lead | Corporate sign-in, least-privilege roles, account-level access checks and separate service identities | Test both allowed and denied reads and approvals across tenants. Record reviewer identity and audit each change. |
| CRM administrator | Dedicated OAuth client, scoped read grants, short-lived tokens, encrypted secret storage and revocation | Verify sandbox permissions, token rotation, task idempotency and rollback. Keep customer messaging disabled. |
| Privacy lead | Data minimization, approved fields, retention, deletion and provider review | Document the data path, consent and contact rules. Validate redaction on representative records and review any hosted processing. |
| Engineering lead | Durable event ingestion, retries, task lifecycle, backups and alerting | Simulate event replays, dependency failures, stale evidence, recovery and credential revocation. |
| Customer success lead | Named reviewers, coverage, response deadlines and escalation route | Review ambiguous cases, agree on task priorities and sign off on the playbooks and baseline. |

## Rollout

1. **Shadow review.** Start with a small approved cohort and read-only CRM access. Keep external writes disabled. Compare proposed actions against blinded human decisions and record disagreements, false escalations and missed issues.
2. **Gated tasks.** Enable internal sandbox tasks only after the reviewers and security owner approve. Validate a current revision again at write time. Use a durable delivery queue with idempotency keys, retry limits and reconciliation. Require separate authorization for any live CRM write scope.
3. **Limited live pilot.** Keep customer contact manual. The customer success lead reviews every proposed task. Engineering monitors error rate, timeouts, missing telemetry, stale approvals, duplicate attempts, citation failures, latency, usage costs and reviewer overrides. Review samples weekly and rerun the baseline after each prompt, model or policy change.

## Stop and recover

Stop immediately on an unauthorized read, forbidden draft, duplicate external task or unexpected message. Disable integrations and queued deliveries, revoke grants, preserve the audit trail and return to manual review. Engineering reconciles tasks with the CRM administrator. Security assesses exposure. Restore the last approved policy and index, repeat the failed checks, and require both operational and security sign-off before resuming.
