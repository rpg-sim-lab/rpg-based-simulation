---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS

## Title
The daily batch keeps the review record of its runs, so that a finding can be looked up without a new run

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src none; layers 1

## Request Summary
Source: request of rpg-planner, sent by rpg-planner-ubuntu, 2026-12-25. Status: ready, measure first.

The batch keeps no positions. A question about goblins on 2026-12-25 could not be answered from it, and the condition to open that question again reads positions. #1327 added a record of where every body is on every tick; the batch does not switch it on.

## Scope
1. Measure first: one 7,200-tick run each of the batch's slowest world (swamp_border_world, 2,394 s for its two seeds in batch 51674504298; frontier_living_world took 2,160 s. This line first named frontier_living_world at 1,274 s, the slowest shard of 2026-12-24) and of the world with the most bodies, with the record on and off. Give the run time, the size of the file raw and packed, and whether the 200 MB cap was reached.
2. Decide from the numbers and write the reason here: all seeds of every world, or only the first seed. All seeds only if no shard takes over 45 min and all packed files of a batch together stay under 500 MB. Otherwise the first seed. If one seed per world is over these limits too, stop and ask testing-planner. (Replaced limit, first filed as: "no shard grows by more than 10%".)
3. Switch the record on for those runs in the workflow, and copy the file out before the run folder is deleted. It goes, packed and named by world and seed, into an artifact of its own that is kept 14 days.
4. The report says per world whether the record is there and whole. A missing file, a footer with the reason `size_cap`, or a gap in `seq` is listed, and is no alarm.
5. The runbook says how to download one record and open it in the review page.

## Out of Scope
- Any change in `src/`, `data/` or `config/`, also of the cap and of the key interval.
- New checks that read positions.
- The rpg gate report.

## Acceptance Criteria
1. The numbers of point 1 are in the ticket, with the decision.
2. A test with a real short run: the file is copied out, is whole and is readable by the reader of the review page. A second test: a run without the file is listed as missing.
3. The state hashes of a batch run are equal with the record on and off. Writing the record counts as tick time, so this holds only where the governor is pinned: show which one the batch uses. If it is not pinned, the hash seed pair gets the same setting on both sides.
4. The first scheduled batch on main after the merge has the artifact.

## Related Tickets
- TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

## Related Docs
- `docs/observability/review_record.md`
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS/`

## Related Code Areas
- `.github/workflows/nightly-batch.yml`
- `tools/test_architecture/rpg_gate_harness.py`

## Assumptions / Open Questions
- The size of a 7,200-tick record is not known. The doc gives about 100 MB an hour for a live server with 100 bodies, at another speed.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
A finding of the batch can only be explained by running the world again.

## Approach
Use the record that exists, and keep its file for two weeks.

## Revert Path
Revert the commit; the record is off by default.

## Implementation Notes
**Probe** (host job q547, 2026-12-25, u24, 1 worker, head c2407d2ca): frontier_extended (most bodies in batch 51674504298), seed 43, 7,200 ticks, record off then on.

| | off | on |
|---|---|---|
| wall s | 1,445 | 1,600 (+10.8%) |
| peak RSS MB | 481 | 467 |

- Record: 5,444,704 bytes raw, 519,363 gzip; up to tick 1,800: 1,925,596 raw, up to 3,600: 3,211,955. The 200 MB cap was not reached; footer `shutdown`, dropped 0, no `seq` gap.
- `final_hash` equal off and on (`2cd1733f...`).
- The +10.8% is one pair and doubtful: `compute_seconds`, which the record does not touch, went from 44 to 72 s in the same pair, and the record's own ticket found no cost within about 5%.
- Only the most-bodies world was probed, not the slowest one (testing-planner: no second pair).

**Decision (testing-planner, 2026-12-25): the record of all seeds of every world.** About 0.5 MB packed per cell, about 12 MB a batch, against 500 MB. The first filed limit, 10% growth of a shard, was stricter than what it protects, the 90 min job limit: the slowest shard took 1,274 s in the batch of 2026-12-24; in the newest batch it is swamp_border_world with 2,394 s (39.9 min). With the probe's +10.8% that would be about 44 min, close under the 45 min limit. The limit is now "no shard over 45 min"; a shard over it falls back to the first seed, which testing-planner decides from the first batch.

**Governor:** every batch cell uses `PinnedNormalGovernor` with the sequential executor and audit mode (`rpg_gate_run.build_kernel`), so equal hashes with the record on and off are promised. The hash-seed pair job gets the same record setting as the shards.

**Where the copy happens:** the shard runs the harness with `--keep-runs` and a later step packs each cell's record out of its run folder. The gate harness is not edited, because its source is part of `harness_hash` and an edit would make older gate baselines stale. A crashed or timed-out cell's record is kept too.

**Not as written:** the review page is not built (TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY is open), so AC2's "readable by the reader of the review page" is checked against the reader rule in `docs/observability/review_record.md`, and the runbook says the page is not built yet.

**After the merge:** AC4 and the shard times are read by testing-planner from the first scheduled batch.

## Test Summary
- Host job q587 at 8e7660be5: `tests/unit/tools/test_nightly_batch_*.py` and `test_replay_completeness.py`, 142 passed. It holds the two tests of AC2: a real short run kept whole, and a run without the file listed as missing.
- `tests/static` 225 passed; code health gate OK.
- Main (#1360, #1362) was merged in afterwards; it changed none of this ticket's Python files, so there was no second host run (testing-planner); CI covers it. Read after the merge: the report job takes `summary.json`, the cause records (`nightly-batch-records-*`, which does not match `nightly-batch-review-records-*`) and the watch lines of `report.md`; `post-report` takes the daily report only.

## Files Changed
- `.github/workflows/nightly-batch.yml`
- `tools/test_architecture/nightly_batch_record.py` (new), `nightly_batch_runs.py`, `nightly_batch_compare.py`
- `tests/unit/tools/test_nightly_batch_record.py` (new)
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The daily batch records where every body is in every cell, packs each record by world and seed into a per-world artifact kept 14 days, and lists in the report which records are whole. AC1 to AC3 are met, AC2 against the reader rule because the review page is not built. **AC4 and the shard times stay open**: testing-planner reads them from the first scheduled batch on main after the merge.
