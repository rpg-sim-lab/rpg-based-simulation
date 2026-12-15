---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN

## Title
The slow defeat corpus test finds no terminal DEFEAT in 400 ticks on main

## Status
OPEN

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

## Files Changed

## Completion Summary
