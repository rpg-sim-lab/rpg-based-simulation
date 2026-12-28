---
status: active
layer: testing
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS: investigation

Written after the code, at the end of the ticket.

- The record (`docs/observability/review_record.md`) is switched by `OBS_REVIEW_RECORD` and writes `review_record.jsonl` into the run folder.
- The harness (`rpg_gate_harness.run_one`) deletes that folder right after the child ends, also when the child failed or timed out; `--keep-runs` stops that. Its source is hashed into `harness_hash`.
- The batch's cells use the pinned governor (`rpg_gate_run.build_kernel`).
- No program reads the record's reader rule yet: the review page is an open ticket. The fixture `tests/fixtures/review_record/frontier_living_world_42.jsonl` is a real record.
- Probe numbers and the decision are in the ticket.
