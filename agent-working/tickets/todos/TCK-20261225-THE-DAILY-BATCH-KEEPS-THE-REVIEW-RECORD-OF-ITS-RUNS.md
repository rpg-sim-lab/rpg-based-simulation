---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS
phase: open
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS

## Title
The daily batch keeps the review record of its runs, so that a finding can be looked up without a new run

## Status
OPEN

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
1. Measure first: one 7,200-tick run each of the batch's slowest world (frontier_living_world, 1,274 s for its two seeds on 2026-12-24) and of the world with the most bodies, with the record on and off. Give the run time, the size of the file raw and packed, and whether the 200 MB cap was reached.
2. Decide from the numbers and write the reason here: all seeds of every world, or only the first seed. All seeds only if no shard grows by more than 10% and all packed files of a batch together stay under 500 MB. Otherwise the first seed. If one seed per world is over these limits too, stop and ask testing-planner.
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
None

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

## Test Summary

## Files Changed

## Completion Summary
