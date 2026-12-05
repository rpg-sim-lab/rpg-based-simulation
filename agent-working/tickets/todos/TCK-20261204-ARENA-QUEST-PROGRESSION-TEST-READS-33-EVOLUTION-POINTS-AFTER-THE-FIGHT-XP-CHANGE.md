---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE
phase: open
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE

## Title
The arena quest progression test reads 33 evolution points, not 10, after the fight-XP change, and the slow suite reports it unowned

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
Filed by testing-planner (ubuntu) on 2026-12-04 while triaging its share of the testing queue (#1045 7417082241). This is report-only, and the cause is not traced.
- Test: `tests.arena.test_arena_quests::test_arena_quest_progression_paid_by_a_funded_treasury` (marked `extra_slow`). It runs in CI in both the legacy and slow steps of `slow-regression.yml`.
- First failing run: 47299646558 at e12635d26 (2026-12-04, schedule). Its `slow_regression_report` annotation lists it as UNOWNED.
- Last passing run: 47087964535 at 078210b4b (2026-12-03). It passed in all 11 tested runs from 45507197194 (11-24) to then.
- Failure: `assert hero.identity.evolution_points == 10` gets 33. The other assertions before it pass: the quest is REWARDED, gold is conserved, nothing is owed, and evolution_level is 2.
- First-parent commits in the window: #1052 (a0f5e471b, a body gains XP for surviving a fight, and kill XP reads properties), #1054 (af27dfe22, the levelling pace is tuned to the owner's target), plus two ticket-only filings (5657dc16e, e12635d26).

## Scope
1. rpg-planner rules whether 33 is the intended result of #1052/#1054. Fight-survival XP or the new kill XP added on top of the quest's 110 would make the test's "110 - 100 = 10" stale.
2. If it is intended, the expected value changes under that ruling, which is an expectation change and an owner ask. If it is not, it is an rpg bug.

## Out of Scope
- Any edit to the test or to `tools/test_architecture/slow_known_reds.yaml` before that ruling.
- The rest of the arena file's tests: both passed on 12-04.

## Acceptance Criteria
1. The ruling is recorded here with its approvals-log comment id.
2. The test is green in a Slow regression run on main, or it has a known-reds entry citing this ticket under the owner's ruling.

## Related Tickets
- TCK-20261204-SLOW-WATCHDOG-DOUBLE-RUNS-AND-RED-DISPATCH-RUNS (same triage pass)

## Related Docs
- `docs/mechanics/01_entity_anatomy.md` (XP scaling)

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/arena/test_arena_quests.py:47-68`

## Assumptions / Open Questions
- The window is read from first-parent history between the two tested heads. Which commit moved the value is not traced.

## Durable state, lifecycle and clocks
None. This is a test expectation only.

## Problem
A new unowned red in the slow suite on main.

## Approach
Rule first (rpg), then update the test or fix the cause.

## Revert Path
Ticket only. Delete this file.

## Implementation Notes
_(none yet)_

Owner ruling 2026-12-05 (folded in by testing-planner; #1045 7436251301, 7436468808, 7436473131, verified by API; ticket text only, no code or entry changed here). Item 1: the value-free form. The expectation becomes `100 + kill grant`, read from the tuned values, not a literal 10 or 33. This replaces the re-measure route. The test edit still needs its own dispatch and the owner's yes for the push.

## Test Summary
Nothing was run. The evidence is the slow JUnit artifacts of runs 47299646558 and 47087964535.

## Files Changed
_(none yet)_

## Completion Summary
_(open)_
