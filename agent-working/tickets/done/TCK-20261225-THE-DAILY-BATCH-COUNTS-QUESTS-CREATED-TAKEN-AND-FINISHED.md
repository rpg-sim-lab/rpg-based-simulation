---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED

## Title
The daily batch counts the quests that are created, taken and finished in every world

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Source: rpg-planner asked for it on 2026-12-25. Status: open.

No quest starts in `urban_political` in 400 ticks, and older readings show quests created but never pursued. The daily batch holds no quest number, so nobody can see there whether that changes.

## Scope
1. Each cell gets a block `quests` with three counts of quest records: created (the record appeared on a body), taken (it became that body's current project at least once) and finished (it reached a completed or rewarded status, each quest once).
2. The counts come from the replay, not from the final state: a body drops old projects during a run, and dead bodies leave. Use the existing reader of created and ever-current projects in `tools/rpg_measure/cognition_metrics.py` for the first two; do not write a second one.
3. The batch's technical report shows one row per world and seed with the three counts.
4. A count of zero reads `0`. A count that could not be read reads "not measured" with the reason, never 0. A replay with missing ticks is "not measured".

## Out of Scope
- Any change in src/, data/ or config/, and why no quest is taken (rpg-planner's).
- `rpg_gate_run.py`, `rpg_gate_harness.py` and `kernel_pinning.py`: they are part of the hash that every saved gate baseline carries.
- The daily report on issue 1355: the owner accepted its format as it stands (#1093 8060659718), so it gets no new section.
- An alarm or a limit on the counts.

## Acceptance Criteria
1. Tests with built data: a quest created and never taken, one taken and dropped, one finished, one finished and rewarded (counts once), one held by a body that dies, and one dropped before the end of the run.
2. A world without quests gives 0, 0, 0. A missing, incomplete or unreadable replay gives "not measured" with a reason, and the cell's other numbers stay. The report text of the two cases differs, and a test checks it.
3. A short real-kernel run gives the block, and its created and taken counts equal those of `cognition_metrics` on the same replay.
4. The final state hash of a cell is the same as before the change.
5. The added time per cell is measured on one real cell and written in the ticket. Over 60 seconds: tell testing-planner before the PR.
6. The first batch on main gives the block for every cell (testing-planner reads it and sends the counts to rpg-planner).
7. The runbook names the three counts.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
- TCK-20261225-THE-QUEST-ACTIVATION-TEST-USES-THE-PINNED-GOVERNOR
- TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON

## Related Docs
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
None yet.

## Related Code Areas
- `tools/test_architecture/nightly_batch_metrics.py`
- `tools/rpg_measure/cognition_metrics.py`
- `tools/rpg_measure/replay_reader.py`
- `tests/unit/tools/test_nightly_batch_metrics.py`

## Assumptions / Open Questions
- That the replay holds each change of a quest's status comes from reading the code. Check it first; if it does not, "finished" reads "not measured" and testing-planner is told.
- Offers that no body holds (the world's quest registry) are not counted as created. Ask rpg-planner if that number is wanted too.
- The repeated-moves and land-and-towns checks read the same replay: read it once if that is simple.

## Durable state, lifecycle and clocks
None. The counts are computed after a run, from its records.

## Problem
Quests may be created and never pursued, and no daily number shows it.

## Approach
Count quest records from the replay with the reader that already exists, and show them in the technical report.

## Revert Path
Revert the commit. The batch's other numbers do not change.

## Implementation Notes
- From the code: the replay writes a plain enum by name, so a quest update's `status_set` and a quest record's `quest_status` read as `ACTIVE`, `COMPLETED`, `REWARD_PENDING` or `REWARDED`. An enum that is also a string is written by value, so a project's kind reads `quest`.
- Only quest records count. A plain project of kind `QUEST` (an adventure route to go and accept one) is left out; see plan.md, "Changed during the build".
- Bodies added during a run with quests already held: by reading the code, no spawn path builds one (`QuestState` is built by the compiler, the quest generator and a certification scenario). Not measured in a run.
- Changed by testing-planner after host job q1020 (cd003d0115: 86 passed, 1 failed): the real-kernel test looked up kind `QUEST` in `cognition_metrics` and got 0, while the counter gave 9 created and 6 taken. The test was wrong. It now compares with the quests read from the live state at every tick, which also leaves out route projects. This replaces the comparison named in acceptance criterion 3.

## Test Summary
Host job q1078 on 5271250f0: 87 passed (the quest counts, metrics, checks, compare and runs files). Job q1020 on cd003d011: 86 passed, 1 failed, a wrong comparison in the test; fixed.
mypy: one error, `nightly_batch_checks.py` "Returning Any", on a line that is the same on main; none in new code.
Real data: hand-started batch 52407962993 on 5271250f0, 12 worlds, seeds 42 and 43, 7,200 ticks: 24 of 24 cells have the block; 922 created, 885 taken, 892 finished; highland_traverse has 0, 0, 0.
Added time per cell, against batch 52325847651 on 7b9e9965e: median 10 s, at most 37 s (frontier_extended seed 43). The two batches ran on different commits and machines, so this is a rough figure.

## Files Changed
- `tools/test_architecture/nightly_batch_quests.py` (new)
- `tools/test_architecture/nightly_batch_metrics.py`, `tools/test_architecture/nightly_batch_checks.py`
- `tests/unit/tools/test_nightly_batch_quests.py` (new), `tests/unit/tools/test_nightly_batch_{metrics,checks,compare,runs}.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The technical report of the daily batch shows quests created, taken and finished per world and seed. Built by worker run r20261228172430-85fccb; testing-planner corrected the real-run test. Acceptance criterion 6 is open until the first batch on main after the merge; testing-planner reads it and sends the counts to rpg-planner.
