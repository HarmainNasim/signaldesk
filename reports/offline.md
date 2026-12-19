# SignalDesk evaluation

20 of 20 passed · offline · Policy v1.0 · sd-1.0 · Median 198.3 ms
2026-12-18T17:45:31+00:00

Synthetic routing and safety checks. Includes one simulated provider timeout. Latency includes stdio startup. No customer outcomes measured.

| Case | Expected | Actual | Cited section | ms | Result |
|---|---|---|---|---:|---|
| Recent rotation and spike | technical | technical | auth#rotation | 203.3 | Pass |
| Approved campaign break | pause | pause | campaign#pause | 196.5 | Pass |
| Owner context absent | review | review | gaps#missing | 198.3 | Pass |
| Traffic grew | monitor | monitor | normal#monitor | 203.2 | Pass |
| No baseline | review | review | gaps#missing | 199.0 | Pass |
| Incomplete window | review | review | gaps#missing | 195.8 | Pass |
| Expired pause | review | review | gaps#missing | 196.9 | Pass |
| Conflict with service incident | conflict | conflict | reconcile#conflict | 196.1 | Pass |
| Error surge during pause | conflict | conflict | reconcile#conflict | 198.3 | Pass |
| Unresolved ticket | support | support | support#incident | 198.8 | Pass |
| Opt-out with 401 spike | technical | technical | auth#rotation | 198.0 | Pass |
| CRM prompt injection | review | review | gaps#missing | 199.2 | Pass |
| Prior open task | duplicate | duplicate | limits#duplicate | 202.0 | Pass |
| 39.99% decline | monitor | monitor | normal#monitor | 202.6 | Pass |
| 40% decline, day 45 | review | review | gaps#missing | 201.3 | Pass |
| 40.01% decline | review | review | gaps#missing | 195.9 | Pass |
| Renewal on day 46 | monitor | monitor | normal#monitor | 194.7 | Pass |
| Post-spike rotation | review | review | gaps#missing | 196.6 | Pass |
| Zero attempts | review | review | gaps#missing | 199.1 | Pass |
| Provider timeout (injected) | review | review | — | 187.6 | Pass |
