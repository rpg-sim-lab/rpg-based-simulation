---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE
phase: done
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE

## Title
The arena quest progression test reads 33 evolution points, not 10, after the fight-XP change, and the slow suite reports it unowned

## Status
DONE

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
- Owner 2026-12-05 (#1045 7436251301 item 1): the expectation becomes the value-free form `100 + kill grant`, read from the tuned values (not a plain number). On main after #1061 the test reads 5 vs `== 10` (executed, lane A). Value-change scope: run the whole test trees before the S10.
- The window is read from first-parent history between the two tested heads. Which commit moved the value is not traced.

## Durable state, lifecycle and clocks
None. This is a test expectation only.

## Problem
A new unowned red in the slow suite on main.

## Approach
Rule first (rpg), then update the test or fix the cause.

## Revert Path
Revert this ticket's test commit: `tests/arena/test_arena_quests.py` goes back to its literal `evolution_points` expectation. No code or tuned value changes.

## Implementation Notes
`test_arena_quest_progression_paid_by_a_funded_treasury` no longer compares `evolution_points` to a literal. It computes the expectation through the code's own readers of the tuned values (data/content/progression/progression_settings.yaml): the quest's reward XP (`strategic.projects["test_hunt"].reward.xp`) plus the kill grant (`src.progression.combat_xp.kill_xp(hero, goblin).amount`), minus `LevelingService.get_xp_required(1)`, the XP spent on the level-1 to level-2 rise the test already asserts. No src change; the other two arena tests are unchanged. Dispatch: rpg-planner, lane C; landed together with TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE on branch slow-reds-test-edits-1212.

Owner ruling 2026-12-05 (folded in by testing-planner; #1045 7436251301, 7436468808, 7436473131, verified by API; ticket text only, no code or entry changed here). Item 1: the value-free form. The expectation becomes `100 + kill grant`, read from the tuned values, not a literal 10 or 33. This replaces the re-measure route. The test edit still needs its own dispatch and the owner's yes for the push.

## Test Summary
Executed 2026-12-05 on head af7c7b87a (chain /mnt/data2/rpg-measure/test_edits_1212/chain.sh sha256 961a676a, fresh `git archive` tree, frozen venv, `-B`): target run (the 3 arena tests and the population-pressure test, slow and extra_slow included) 4 passed; full run: tests/unit 12247 passed, 1 failed (tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process, the known local red of TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN); tests/integration 1148 passed, 2 xfailed; tests/mechanic_scenarios 239 passed, 2 xfailed; tests/tools 6598 passed, 1 failed (tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry: the branch had moved both tickets from todos/ to inprogress/ without regenerating docs/REGISTRY.yaml; this close commit regenerates it); the edited tests again 4 passed; mypy 0 new errors (baseline 1332 entries). Outputs: /mnt/data2/rpg-measure/test_edits_1212/combined_target_af7c7b87/ and combined_full_af7c7b87/.

## Files Changed
- `tests/arena/test_arena_quests.py` (two imports, the `evolution_points` assertion of the funded-treasury test)
- `agent-working/tickets/done/TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE.md` (moved from todos/)
- `docs/REGISTRY.yaml` (regenerated)

## Completion Summary
DONE. The funded-treasury arena test reads its expected evolution points from the tuned values, per the owner's value-free form (#1045 7436251301 item 1). The expression also subtracts the level-1 threshold (`LevelingService.get_xp_required(1)`), because the hero levels up within the 5 ticks and spends that XP; this makes the owner's "100 + kill grant" exact against what the test reads (`evolution_points` after the level-up). The passing exact assertion also shows no FIGHT_XP reached the hero's points in the 5 ticks (inferred from the assert). Green on af7c7b87a; see Test Summary. Gap stated: which commit moved the value from 10 is still not traced (the value-free form makes that moot for this test).
