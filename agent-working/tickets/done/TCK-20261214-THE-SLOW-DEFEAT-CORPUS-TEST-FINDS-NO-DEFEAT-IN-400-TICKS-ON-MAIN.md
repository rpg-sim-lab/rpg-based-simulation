---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN

## Title
The slow defeat corpus test finds no terminal DEFEAT in 400 ticks on main

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 0-60; layers 2

## Request Summary
Lane B's check_v2 (/mnt/data2/rpg-measure/engage-rejected/check_v2/) re-ran tests/mechanic_scenarios/test_entity_death_authority_boundary.py::test_defeat_deaths_are_recorded_in_unscripted_corpus_play on a clean archive of main e84069e81: rc=1 (executed), "AssertionError: expected at least one terminal DEFEAT within 400 ticks of the corpus run" / assert [] (line 230). The test is @pytest.mark.slow, so main's push CI (green) does not run it. This fits #1127's finding that combat vanishes after the day/night change because hunts need prey within the 10-tile reach.

## Scope
1. Date it first (lead): run the slow test at 22a3deb6d and at 5f3a0d0f1 (before and after #1123, the day/night change). Bisect further only if needed (a queue ask). Then choose between "test window" (the fragility in TCK-20261010) and "behaviour".
2. If the cause is the intended day/night or hunt-reach behaviour: re-pin the test's corpus window or world so it still proves its law, which is that defeat deaths go through the authority boundary. Planner ruling plus a cite.
3. If it is a defect: fix it, or route it to the owning ticket.

4. Name the slow-lane gap: the S10 checks for a behaviour PR must include the slow tests in the domains it touches (here mechanic_scenarios); #1123 apparently missed this. Propose the rule to the lead for rules_in_force and the check kits.

## Out of Scope
- The hunt-search design (TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH).

## Acceptance Criteria
- The test is green on main, or a ruled replacement proves the same law.
- The cause commit is named.

## Related Tickets
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE (#1127)
- TCK-20261010-DEFEAT-CORPUS-TEST-WINDOW-DEPENDS-ON-PURSUIT-GEOMETRY (done; the same test went red when #474's intercept change moved one death, a window/geometry fragility)
- TCK-20261008-DEFEAT-CORPUS-TEST-RUNS-AN-UNPINNED-KERNEL-AND-ITS-DEFEAT-COUNT-VARIES-ON-IDENTICAL-CODE (done)

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- None yet.

## Related Code Areas
- tests/mechanic_scenarios/test_entity_death_authority_boundary.py

## Assumptions / Open Questions
- DATED 2026-12-15 (q33, kit slow-defeat/date_defeat_v1.sh 7977680a, executed, one run per side): passes on 22a3deb6d (rc 0, 9.4s) and fails on 5f3a0d0f1 = #1123 the day/night change (rc 1: no terminal DEFEAT within 400 ticks). CORPUS_SEED 45 and window 400 are the same on both. The mechanism is not traced. Steps 2-3 wait for TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (same combat paths); re-run the test on the P1 head first.


- STILL RED on main 9e5e06b1d (q60, kit date_defeat_v3.sh 49498eac, executed, rc 1, 1 item collected: "expected at least one terminal DEFEAT within 400 ticks"). q59 was a withdrawn ask: date_defeat_v2.sh was generated empty (0 bytes, sha e3b0c442) by a sed error of mine, never approved, never run.
- TRACE (q61, defeat_trace_v1.sh c58ef371, executed, outputs /mnt/data2/rpg-measure/slow-defeat/defeat_trace_v1/analysis.out; trees deleted S13): the test's own corpus path, 400 ticks, on 22a3deb6d / 5f3a0d0f1 (#1123) / 9e5e06b1d. (a) On 22a3deb6d the first DEFEAT is t141 (body 40, a MONSTER, hit by 49 at t140), not the "s45 t87, bandit 16 killed by escort 20" of the test's comment. (b) a22 -> #1123: the first differing body state is t29: body 19 has hp 65 against 80, its hit by 15 lands at t28 in a22 and t30 after #1123 (a 2-tick delay); hits 190 -> 138 and the a22 deaths of 45 (t98), 40 (DEFEAT t141), 50 and 49 do not occur. Partly traced: the line that delays the hit is not named. (c) The night finding (inspected, not a defect claim): is_night is true on all 400 ticks in all three arms, so the corpus window is one night and #1123's rest-by-time-of-day rule applies throughout; per-body sleep state was not captured. (d) #1139: from t2 13 bodies differ in position (14-19, 21, 23, 25, 26, 39-41): in 5f3a0d0f1 bodies 14-19, 21, 39-41 step at t2, in 9e5e06b1d bodies 22, 23, 25, 26 do; the decision-32 wake now uses the attack reach (2.270), inspected from the scheduler diff, not traced body by body; hits 138 vs 141, first hit t9 vs t14.
- Window data to t1200 (same path, seeds 42-46): 5f3a0d0f1: s42 311, s43 632, s44 1036, s45 417, s46 491. 9e5e06b1d: s42 102 (body 19, SHOPKEEPER), s43 none, s44 295, s45 625, s46 none. DEFEATs still occur past 400, so the law the test proves holds: a window/seed premise problem, not a defect.
- RULING (rpg-planner, owner #1045 7580614369; rpg-designer's sweep ruling 2026-12-15 amending 1d139b12 for this test only): CORPUS_SEEDS = (42, 43, 44, 45, 46), window 400, the sweep stops at the first seed that records a DEFEAT; assert on the record (victim, death_tick, death_reason "DEFEAT", inactive, not alive); the failure message lists each seed's first-DEFEAT tick or "none"; the known-red entry is deleted. The seed sweep is therefore DONE in this change (not a follow-up). If no seed records a DEFEAT within 400 ticks, report it; do not widen the window. The test has been re-sized four times, each by a behaviour change.
- Step 4 (the slow-lane rule) is already in force: owner #1093 7709730784.

## Durable state, lifecycle and clocks
N/A: a test and its corpus window.

## Problem
A slow law test has been red on main, unseen, because CI skips slow tests.

## Approach
Bisect, name the cause, then re-pin or fix.

## Revert Path
One commit.

## Implementation Notes

## Test Summary
- q63 (reseed_check_v1.sh dc2e2f51, head e742aefd9, main 9e5e06b1d, executed): alone 1 passed (s42, 9.9 s); control (a scratch copy with CORPUS_DEFEAT_WINDOW = 50, never committed) rc 1 with "AssertionError: expected at least one terminal DEFEAT within 50 ticks in one of the seeds (42, 43, 44, 45, 46); first DEFEAT tick by seed: s42 none, s43 none, s44 none, s45 none, s46 none" (not vacuous); tests/mechanic_scenarios not slow 244 selected = 241 passed + 2 xfailed + 1 xpassed; slow 1 selected, 1 passed (244 deselected; the defeat test is the only @slow test in the directory); tools_known 184 selected, 184 passed (test_slow_regression_report, test_known_reds, test_slow_regression_report_golden, test_rpg_gate_cognition, tests/static/test_ci_slow_workflow_shape). Every step complete (selected = accounted, no INTERNALERROR); red ids 0, so no rerun against main was needed.
- Known gap: the t29 hit delay and the t2 wake-reach effect are not traced to a line; per-body sleep state was not captured.

## Files Changed
tests/mechanic_scenarios/test_entity_death_authority_boundary.py (seed sweep, record asserts, comment block, docstring premise); tools/test_architecture/slow_known_reds.yaml (the defeat entry deleted); this ticket. Kits under /mnt/data2/rpg-measure/slow-defeat/.

## Completion Summary
The test is green on main by a ruled replacement that proves the same law: a seed sweep 42-46 at window 400. Cause commit: #1123 (5f3a0d0f1) removed the s45 DEFEAT in the 400-tick window; #1139 (9e5e06b1d) moved the corpus again from t2. Window/seed premise, not a defect.
