---
status: historical
layer: ai
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261227-A-WORKER-HANDS-ITS-NOTE-TO-THE-NEXT-ONE-AND-STEPS-FIT-ONE-RUN
date: 2026-12-27
---

# Investigation

- `_previous_run` (`tools/sessions/headless_worker.py`) prints nine keys of the latest ended run's record. `evidence` is not one of them, and it is where every worker of 12-26 and 12-27 put its text (280 to 1,490 characters).
- `report.json` holds the whole report and is one of the two files `prune-logs` keeps, so no copy in the record is needed.
- Start packs of those runs: 9,000 to 23,000 characters, against a cap of 80,000. There is room.
- `peak_context_tokens` and `cost_usd` are in `run.json` already. `wait` and `runs` both print through `_describe`.
- The hint is advice for the planner, not a limit on the worker, so its number does not belong in `limits.yaml`.
