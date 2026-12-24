---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
date: 2026-12-24
tags: [testing]
---

# Investigation

- `tools/test_architecture/nightly_batch_runs.py` split the seeds of each world into two jobs (the harness has no seed filter). With 2 seeds that
  gives jobs of one cell each, so one of the two workers would be idle.
- `tools/test_architecture/nightly_batch_compare.py` held both trial stop rules (extinction share, deaths and person-days t-test) and the spread
  table that only served them. Owner #1093 8024911069 makes deaths and extinctions lists.
- The harness writes a `no-data` document with `reason` for a failed or timed-out cell and no document for a cell no job ran, so a crash and
  "not run" can be told apart without a harness change. Its `.cost.json` gives the wall time.
- Nothing outside the two modules and their tests reads `baseline_run_ids`, `cleared_run_ids` or `trial_text_figures`.
- The last good 3-world batch has other cells than the new set, so the lookup must match on the cell set.
