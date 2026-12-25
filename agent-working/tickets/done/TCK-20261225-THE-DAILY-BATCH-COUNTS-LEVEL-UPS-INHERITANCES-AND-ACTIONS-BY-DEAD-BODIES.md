---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES

## Title
The daily batch counts level-ups, inheritances and actions by dead bodies, so new game logic shows up in the full run

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Source: owner decision #1093 8052176932 (2026-12-25), sent by lead-planner-u24. Status: open.

The daily batch says whether a run crashed or broke a hard rule. It does not say whether newly merged logic ran at all. The owner wants counts, starting with actions by dead bodies (#1318), inheritances (#1320) and level-ups (#1316).

## Scope
Three counts per cell, in the summary and in the report, read only from what a run already records. The sources below come from reading the code, not from a run; check them first.
1. Level-ups: reuse the count of every event type that PR #1332 already puts in each cell (`level_up`); do not count again. Only the display and the completeness check are new: an information event can be sampled when the recorder is under pressure, so say how the report knows that none was lost.
2. Inheritances: the run ledger's transfer tally by source kind and result, kind INHERIT. Accepted and rejected are separate numbers.
3. Actions by dead bodies, as two separate numbers:
   - in a tick after the body's death tick (the cause record's death row against the replay's updates and the attack rows): expected 0;
   - in the same tick as its death, which is what #1318 changed. A body may rightly act and then be killed in that tick. If the record does not hold the order inside a tick, this number is not measured, and the report says so.
4. The report lists the counts per world, beside the last good batch. They raise no alarm.
5. The runbook says what each count means and what a 0 means.

## Out of Scope
- Any change in src/, data/ or config/, and any new event. A count that cannot be read is reported to testing-planner with the reason.
- SimQ scores, pins and tuning.
- An alarm on any of these counts.

## Acceptance Criteria
1. Each count has a test on a real run's records (a short kernel run), with a control in which the logic ran and the count is above 0.
2. Missing data reads "not measured", never 0. A test shows it for each count.
3. A 0 is checked against a second source in the ticket: final levels against starting levels, and deaths of bodies with an heir against inheritances.
4. The first scheduled batch on main after the merge gives the counts for all 24 cells (testing-planner reads it; changed by testing-planner 2026-12-25 from a separate dispatch), and the added time per cell is written in the ticket.
5. The diff changes nothing in src/, data/ or config/.

## Related Tickets
- TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
- TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED-AND-CHECKS-EACH-WATCH-LINE
- TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/observability/cause_record.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES/`

## Related Code Areas
- `tools/test_architecture/nightly_batch_metrics.py`
- `tools/test_architecture/nightly_batch_compare.py`
- `tests/unit/tools/test_nightly_batch_metrics.py`

## Assumptions / Open Questions
- PR #1332 changes the same files, so this work starts on its branch head and goes to main after it.
- Whether the order inside a tick can be read at all is open (Scope 3).

## Durable state, lifecycle and clocks
None. The counts are computed after a run, from its records.

## Problem
A merged change can have no effect in the full run, and the report would look the same.

## Approach
Count what the run already records, and show the counts beside the last good batch.

## Revert Path
Revert the commit. No other code reads the counts.

## Implementation Notes
- Added time per cell, an estimate: the probe's analysis took 7 s and 16 s at 2,400 ticks, so about 21 to 48 s at the batch's 7,200 ticks. The first batch shows the real figure.
- A whole replay was seen at 2,400 ticks only. If it is not whole at 7,200, the dead-body count reads "not measured" with the reason.
- New module `nightly_batch_logic.py` (standard library): the counts and their report section. The cell gains `inheritances` and `dead_acts`; level-ups are the `level_up` entry of the cell's event counts.
- testing-planner's limits (2026-12-25): level-up total only; after-death blows, meals and loot, moves only if the replay read is cheap (it is: one pass, 7 s and 16 s at 2,400 ticks, moves included); the death tick prints "not measured".
- Probe (host job q529, head daecf3086, seed 42, 2,400 ticks): `level_up` equalled the levels gained by the bodies (crowded_frontier 2 and 2, frontier_living_world 13 and 13), no event shed or queue-dropped. Accepted INHERIT 15 of 17 deaths with an heir, and 29 of 39; the gap is read from the code as estates with no coin or goods, not checked body by body. INHERIT does not appear in the replay, so the tally is the only source. A cause row is one tick after `DeathRecord.tick` (56 of 56); blows and the replay's death carry `DeathRecord.tick` (all). Replay whole in both runs. After-death blows, moves, meals, loot and attack rows: 0.
- The probe's copies of the run records (`probe1/runs`, `probe1/cause`, 419 MB) were deleted after reading, as rpg-planner asked; the `.out` files are kept.
- A real run cannot give an after-death act, so the control for that count declares a moving body dead at the start of the same records.

## Test Summary
- q536 (head 79a7edceb, the six `test_nightly_batch_*.py` files): 116 passed, 1 failed, in the new real-run test, which wrote to the kernel's read-only state.
- q544 (head b0d133200, the fixed file only; the other files and `tools/` unchanged since q536): 5 passed. The real run counts a level-up and an accepted inheritance; the dead-body control counts moves.
- Review: testing-planner read the diff at 79a7edceb (message, 2026-12-25): nothing to change. The later commit changes the test file only.

After the first push (PR #1344) the real-run test failed on CI: no death row for the planted body.
- Cause: the scene. The planted body had coin, bought a meal and lived; no death, so no row. q549 showed it alive at tick 150 on the pushed head, on it merged with a763840e2 and on it merged with d69e67820. It passed in q544 on b0d133200 (base daecf3086) and fails from a0dfaa799 on; which game change between the two moved it is not traced.
- Test fix: the body starts at its maximum age, so it dies of old age whatever it does. The test asserts the death from the kernel's state before it asserts the row.
- Counter fix (`dead_acts`): an old-age death deactivates a body and leaves `combat.alive` set, so a body counts as living only when `combat.alive` and `lifecycle.active` are both true. One unit case added.
- q556 (head of this fix): the file 6 passed once on the head, 3 times with main a384b475e merged in, and once more with 6ee963d66 also merged in. Control without the old-age setting: fails with "the planted body did not die".

## Files Changed
- `tools/test_architecture/nightly_batch_logic.py` (new)
- `tools/test_architecture/nightly_batch_metrics.py`, `nightly_batch_compare.py`
- `tests/unit/tools/test_nightly_batch_logic.py` (new)
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The daily batch now counts level-ups, inheritances and acts after death per world, beside the last good batch, with no alarm and no `src/` change. The proof on all 24 cells is the first scheduled batch after the merge.
