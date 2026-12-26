---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS

## Title
The SimQ nightly also runs the 200-tick keys at 1,000 ticks, as rows without a pin that raise no alarm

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
files 4; src none; layers 1

## Request Summary
Source: owner decision #1093 8052270520, step 1 (2026-12-25), sent by lead-planner-u24. Status: open.

In nightly 51602940666 the SURVIVAL pillar was scored in 1 of 51 keys at 200 ticks, and in 14 of 18 at 1,000 and 2,000. Most short keys say nothing about it.

## Scope
1. The plan adds one 1,000-tick key for each anchored 200-tick key (51 on 2026-12-25), same world, profile and seed. A key that is already anchored at 1,000 ticks is not run twice.
2. These keys are marked as without a pin. They are never compared with a pin or with the night before, and never make the night red. A failed run among them is listed by name with its reason.
3. The report shows them in their own short section: per pillar, how many of these keys have data, beside the same number for the 200-tick keys.
4. The rows are kept in the nightly's rows file, marked, so later work can read them.

## Out of Scope
- New pins, weights, thresholds, or any change in src/, data/ or config/.
- The scorer fix (TCK-20261225-SIMQ-COGNITION-NEVER-SCORES-LEAD-CERTAINTY-AND-GOAL-CHANGES).
- The nightly's start time, which rpg-planner changes. A needed workflow edit is agreed with rpg-planner first.

## Acceptance Criteria
1. The verdict and the lists of the pinned keys are the same with and without the new rows. A test shows it.
2. A test shows that a moved score and a failed run of a key without a pin leave the night green, and that a failed pinned key still makes it red.
3. The confirm mode and the previous-night lookup ignore the new rows.
4. One dispatch on a branch runs all keys. The ticket gives the wall time and the runner minutes before and after, and the number of scored rows per pillar at 200 and 1,000 ticks.

## Related Tickets
- TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
- TCK-20261225-SIMQ-COGNITION-NEVER-SCORES-LEAD-CERTAINTY-AND-GOAL-CHANGES

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/rpg_measure/simq_nightly.py`

## Assumptions / Open Questions
- PR #1332 changes the same tool, so this work starts on its branch head.
- Estimate before the first run: 20 to 40 more runner minutes a night, 5 to 10 minutes more wall time.

## Durable state, lifecycle and clocks
None.

## Problem
The short keys are too short for hunger and for most fights, so the nightly has no data there.

## Approach
Add longer keys to the plan, and keep them out of every verdict.

## Revert Path
Revert the commit. The pinned keys are untouched.

## Implementation Notes
Base: daecf3086 (PR #1332 head). 81 anchored keys, 51 at 200 ticks, 6 of them anchored at 1,000 ticks too, so 45 keys are added. The mark is set in
`collect` from the plan's `unpinned` list; `compare` and the previous-night lookup skip marked rows. Confirm mode takes keys by name and reads no rows,
so nothing changes there. The red demo moves a pinned row only. No workflow edit: the plan command reads the anchors itself. The workflow header
still says it runs every anchored key; that is left to whoever edits the file next.

## Test Summary
Host job q528 at 5ca97ba4f: `tests/tools/test_simq_nightly.py`, `test_simq_nightly_issue.py` and `test_ci_simq_nightly_workflow_shape.py`, 48 passed.
AC1 to AC3 are covered by fixture rows. AC4 is below.

Dispatch 51713712271 (branch head c2407d2ca, PR #1344, 2026-12-25, success) against scheduled run 51602940666 (3bafb548b). 81 pinned keys and 45 without
a pin ran. The four shard jobs took 2,349 s of runner time against 1,143 s; all jobs 2,437 s (40.6 min) against 1,217 s (20.3 min). Longest shard 629 s
against 356 s. Wall time: 13.1 min by the tool's report, 13.7 min from run creation to last update (8.8 min before). Job times read with `gh run view`.

| pillar | scored at 1,000 ticks (of 45) | scored at 200 ticks (of 51) |
|---|---|---|
| AGENCY | 13 | 15 |
| COGNITION | 11 | 9 |
| COMBAT | 25 | 21 |
| ECONOMY | 42 | 28 |
| FACTION | 15 | 0 |
| INFORMATION | 27 | 29 |
| NARRATIVE | 39 | 44 |
| PROGRESSION | 45 | 20 |
| SOCIAL | 36 | 37 |
| SURVIVAL | 40 | 0 |
| WORLD | 45 | 42 |

## Files Changed
- `tools/rpg_measure/simq_nightly.py`
- `tests/tools/test_simq_nightly.py`
- `docs/simulation_quality/audit_workflow.md`

## Completion Summary
The SimQ nightly also runs the 45 keys that had only 200-tick data at 1,000 ticks, without pins; their rows are listed and never make a night red.
