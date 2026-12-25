---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY
artifact_type: investigation
tags: [process-improvement, agent-monitoring]
---

# Investigation

Written at close (2026-12-24) from the ticket, the commits and the saved job outputs.

- Code read on 2026-12-23: one non-test reader of a moved kind went past `read_paths()`, `simq-audit.js` Step 2.
- First run of the flip build (q358): 46 failures were tests reading hook rows from git shards; 3 in `test_secret_redact.py` depended on free disk.
- The `MemoryError` of q336 is not from the store code (q356; criterion 7 in the ticket).
- Seven guard files read git shards only and could not see a stray row in the store (criterion 10).
