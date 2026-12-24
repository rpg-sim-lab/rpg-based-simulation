---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261130-TWO-NAVIGATION-TRACKING-TESTS-FAIL-ONLY-AFTER-THE-ENGINE-AND-ARCHITECTURE-CHUNK
phase: done
date: 2026-11-30
tags: []
---

# TCK-20261130-TWO-NAVIGATION-TRACKING-TESTS-FAIL-ONLY-AFTER-THE-ENGINE-AND-ARCHITECTURE-CHUNK

## Title
Two navigation-tracking tests fail only after the engine and architecture chunk in one process, on main too

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30. EXECUTED by lane A (same order and flags): tests/unit/engine + tests/architecture + tests/mechanic_scenarios in one process, -m "not slow and not extra_slow", gives 2 failed, 2102 passed on branch head 406a6c389 and the SAME 2 on main 6d7b8f93c: tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py::test_navigation_target_tracks_the_opponents_live_position and ::test_navigation_target_is_not_frozen_while_the_opponent_moves ("entity 44: 0 pursuit ticks (skipped: {'no_target': 60})"). They pass alone, in mechanic_scenarios alone and in a 3-file run on main.

- INFERRED: the test kernel degrades (a probe printed a WatchdogTrip, 21.56 ms vs 20 ms) after a long process; TCK-20261116-A-TEST-KERNEL-DOES-NOT-DEGRADE-BECAUSE-AN-EARLIER-TEST-USED-MEMORY (done) is the same family. Not traced.

## Scope
1. Find what makes the kernel degrade or the target go missing after the long chunk; make the two tests not depend on it (a pinned governor, as that family's fix did). No assertion weakened.

## Out of Scope
- Any RPG logic.

## Acceptance Criteria
- The 2100-test chunk is green on main with those two tests, and both still fail when the ENTITY_MOVE dispatch's live re-resolution of a tracked target is broken (candidate_selector.py `resolve_live_tracking_target`, the `return tracked_entity.navigation.position` line: mutant M1 turns both red, S9 7556975098). A freeze of the decision-time pursuit target (tactical.py, the `# Pursuit` target_pos line) alone is not visible to this file (S9 7556689203).

## Related Tickets
- TCK-20261116-A-TEST-KERNEL-DOES-NOT-DEGRADE-BECAUSE-AN-EARLIER-TEST-USED-MEMORY (done)
- TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP (found in its gate)

## Related Docs
None.

## Related Stored Artifacts
- /mnt/data2/rpg-measure/closing_focused/zh_big_main.out, /mnt/data2/rpg-measure/zero_hp_alive/zh_big_branch.out

## Related Code Areas
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py

## Assumptions / Open Questions
- Cause not traced.

## Durable state, lifecycle and clocks
- None.

## Problem
The two tests read the default governor, which follows live memory and time (tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py:151); the frozen-target test also passed under mutant M1.

## Approach
#1087 pinned the governor. Here the frozen-target test also requires that no target is kept while the opponent moves 2 tiles; the forage test that failed in the same chunk gets the same pin.

## Revert Path
Revert the test-only commits.

## Implementation Notes
Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Not re-checked, because it needs the engine+architecture+mechanic_scenarios chunk in one process (heavy, needs GO). Disposition: keep OPEN, and pair it with TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN. Both point at kernel degradation after a long process (a WatchdogTrip probe).
- 2026-12-09 (rpg-implementer, owner #1045 7556612724): the governor pin landed for tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py in #1087 (`governor=PinnedNormalGovernor()` in `_run()`, all asserts unchanged). Diag evidence #1045 7556586015: 0 of 440 pairs diverged in isolation (main and head, default and pinned governors, load arm), so the CI divergence was not reproduced; the RSS trigger is inferred. This ticket's AC (the long chunk green on main, and its other test) stays open.
- 2026-12-24 (testing-implementer-2, q389, head db5bb91b8, EXECUTED): engine + architecture + mechanic_scenarios in one process: 1 failed, 2954 passed; all three navigation tests PASSED. The failure is test_forage_loop_wild_food::test_main_arm_the_stripped_patch_is_depleted_and_then_recovers, another file. Mutant M1 (resolve_live_tracking_target returns fallback_target): only test_navigation_target_tracks_the_opponents_live_position is red (tick 10, 3 tiles lag); test_navigation_target_is_not_frozen_while_the_opponent_moves PASSES, so the AC's "both fail" does not hold today. That the #1087 governor pin is what fixed the chunk failure is inferred; the unpinned run was not done.
- 2026-12-24 (q396, head db5bb91b8, kit_edits.sh sha256 1b614504d5b2c6286577b13865ce1cde25a683ddb277c734266cbb66abc659c5, EXECUTED): navigation file on main 3 passed; under M1 both named tests red, 1 passed (the AC holds now).
- Forage (test_main_arm_the_stripped_patch_is_depleted_and_then_recovers), unpinned with a forced governor mode: DEGRADED red with the group run's message "the patch was never stripped to 0"; CONSTRAINED 5/5 green, so it did not reproduce it. Pinned: 5/5 green in both. That the original red run was in DEGRADED is inferred: its log does not show the mode.
- Chunk with both edits, one process: 2955 passed, 3 skipped, 2 xfailed, 1 xpassed (test_hunting_kill_to_meat, already item 2 of TCK-20261216-TWO-XFAIL-TESTS-PASS-AND-THEIR-XFAIL-REASONS-ARE-STALE).
- That the #1087 pin is what fixed the navigation chunk failure is inferred.

## Test Summary
q396 above; V5 and data/runs results are in TCK-20261217.

## Files Changed
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/mechanic_scenarios/test_forage_loop_wild_food.py

## Completion Summary
Both navigation tests are green in the long chunk and red under M1; the forage test no longer depends on the live governor.

