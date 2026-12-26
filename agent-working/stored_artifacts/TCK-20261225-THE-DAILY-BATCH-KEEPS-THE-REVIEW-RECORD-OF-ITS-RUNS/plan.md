---
status: active
layer: testing
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS: plan

Written after the code, at the end of the ticket.

1. `tools/test_architecture/nightly_batch_record.py`: pack a cell's record to gzip by world and seed, read its state by the reader rule (whole, missing, size_cap, gap, cut, copy_failed), list the states in the report.
2. `nightly_batch_runs`: `keep-records` command; each cell carries `review_record`. `nightly_batch_compare`: the report section; the field is left out of the repeat comparison (the size holds the run id).
3. Workflow: record on in the shard and hash-seed jobs, `--keep-runs`, a packing step that cannot fail the job, one artifact per world kept 14 days.
4. Runbook section. No change in `src/`, `data/`, `config/` or the gate harness.
