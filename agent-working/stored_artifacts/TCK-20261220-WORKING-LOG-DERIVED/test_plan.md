---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-WORKING-LOG-DERIVED
artifact_type: test_plan
tags: [process-improvement, agent-monitoring]
---

**Option B chosen:** tests are one per moved reader (a shard-only row is returned), void, CSV+shard de-duplication, reopen rows kept, and the export. The table below is plan A's and is not being built.

# Test plan (plan A; all under tests/tools, tmp roots, no real data rewritten)

| test | checks | AC |
|---|---|---|
| record carries `log` | closure tool writes the six fields; the row and record are equal | 1 |
| second close | different status writes `.c2`; same (status, title) writes nothing | 1 |
| refused duplicate | no record is left behind | 2 |
| view union | CSV + shard + record rows; a row in two sources appears once; void applied | 1, 2 |
| view drops nothing | every CSV and shard row is in the view, including ones without a record; a bad record file is counted and reported | 2 |
| `--compare` normal and failure | equal fixture passes; missing record, missing row and one differing field are each listed, non-zero exit | 1, 2 |
| done-checker | ticket without a record WARNs, with one does not; exit code unchanged (report-only) | 3 |
| flag on / off | on: a shard row is written; off: none, a line says so, void rows still write, view still shows the closure from its record | 4 |
| flag off then on | rollback: the next close writes a row again, no double in the view | 4 |
| pipeline path | Finalize prompt passes the fields (string pin, beside `test_finalize_working_log_uses_helper_pin.py`) | 1 |
| stage 2 readers | each moved reader sees a record-only row | - |

Existing to rerun: `test_working_log_writer.py` (incl. the sole-writer AST test; the view must not open the CSV for writing), `test_validate_working_log.py`, the duplicate-check, integrity-backlog, done-checker, closure-record and close-ticket tests, `test_agent_working_paths_guard.py`; `tests/integrity/` runs in CI.

Real-data check (read-only, at PR 1): `--compare` on the tree lists 0 unexplained rows; `--export` row count equals CSV plus pending shards.
