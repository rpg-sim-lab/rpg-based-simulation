---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
phase: done
date: 2026-11-22
tags: []
---

# TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT

## Title
Step A of the goblin-30 fix: a RESOLVED objective keeps pulling a subject, so a decided flight is pulled back toward the finished goal again and again; flight must hold while its threat holds

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
rpg-designer's ruling on motive stage 2 (#715 7076126573; read notes at /mnt/data2/rpg-measure/o3prime_stage2_83a752cd_designer_read/read_notes.txt; seal 4e97ee4d; VALID), Defect 1, attributed to #953/#954.
- NEW s42, goblin 30, t1801-2710 (dies t2610):
  - its current project is fatigue, with objective fatigue_20003 (reach_location, inn 20003) in status RESOLVED in 819 of 910 rows;
  - its mode is REGROUP for 691 ticks and RETREAT for 202, with 44 REGROUP→RETREAT and 44 RETREAT→REGROUP switches;
  - meanwhile wolf 46 holds THREATENING at distance 1 (goblin→wolf THREATENING, wolf→goblin PREDATION).
- So flight IS decided, and then pulled back to REGROUP toward the resolved goal.
- BASE s45, same goblin: the fatigue project is ACTIVE and flight holds (RETREAT 1012 of 1383 ticks, only 9 RETREAT→WANDER).
- This breaches owner point 1 ("a resolved goal never blocks"; Bible ch04 sentence) and point 3 (the AGENCY-07 amendment "flight holds once decided", owner #715 7076096298). Owner order: Step A = points 1-3, before Step B (#715, "fix 1-3 first, point 4 as separate step").

## Scope
1. (a) A RESOLVED or FAILED objective gives no direction. Its project advances or completes in the same pass, except a fatigue project whose body is lodged: it stays ACTIVE until the rest ends, and leaving unrested makes the objective ACTIVE again (or ends the project if the bed is gone). (2026-12-23, rpg-planner ruling; was "advances to its next objective or completes in the same pass", ch04 goal lifecycle.)
2. (b) A decided flight holds while the same threat is present, per the AGENCY-07 amendment. Flight ends only when the threat term no longer holds, or at safety. The reach distance, safety and hysteresis are engineering; any constant goes in data.
3. Mechanic-scenario tests (the tests/mechanic_scenarios pattern), with the designer's invariants verbatim (drafts/rpg-planner-goblin-fix-invariants.md):
   - N = 2 kind pairs chosen by properties (for example wolf→goblin, wolf→small_plant_eater) × 3 fixed seeds = 6 cases, and ALL must hold;
   - A1 wary, no panic; A2 approach, then flee; A3 flight holds; A4 a resolved goal never blocks; A5 danger over need; A6 wakes when hit;
   - A7 NEED PATH YIELDS TO A PRESENT THREAT (rpg-designer, 2026-11-22, from #995's integration probe): a subject whose need step's route would put it adjacent to a hostile that is a present threat to it does not take that step; it flees or holds per A2/A3. One case is #995's broke variant of tests/integration/observability/test_starving_subject_eats_past_a_hitter_left_behind_through_the_real_kernel.py: a wounded gold-0 worker whose FORAGE route (opening_steps._forage_step, node 10005) runs onto a held raider's tile and dies at t25. That test lands as a STRICT xfail citing A7 and flips to pass when this ticket lands. The cause is pre-existing, EXPOSED by #781's free-meal removal (forage was never chosen while a free meal sat 2 tiles away). Probe: /mnt/data2/rpg-wt/freemeal-logs/read_probe_all.py 99245351…, scene1.txt.
     A SECOND case (rpg-designer, 2026-11-22): #995's broke variant of tests/integration/observability/test_starving_wounded_merchant_eats_through_the_real_kernel.py. A gold-0 merchant's own FORAGE steps at t5-t7, (42,31) → (42,30) → (42,29), pass a STILL predator at (41,30) at Chebyshev 1 (the metric counts only the merchant's own steps against the predator's prior tile). It's a STRICT xfail at #995 fb71ed342. Both xfails are this invariant's acceptance tests and flip to pass when A7 lands.
   - each with a failing control (the pre-fix tree, or the guard removed).
4. Bible ch04/AGENCY-07 evidence lines updated to SUPPORTED with the test paths; a divergence entry (Bug Fix) and parity.
5. A re-trace on the motive kit to judge points 5 and 6: R7 no-decision PASS in NEW s42/s45, and R6 NEW ≤ 2× BASE. That needs its own S9.

## Out of Scope
- Fighting back (Step B: TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN).
- The strike permission defect (TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS).
- Kind-specific logic of any sort.

## Acceptance Criteria
1. A1, A2, A4 (direction part), A5 and A6 hold in all 6 cases, except A1 goblin-43 (moved to TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE); A4's slot part moved to TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS; each fails on its control. (rpg-planner 2026-12-23. A3 and AC 2's re-trace are in TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS. A7 and its two strict xfails are in TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE.)
2. Moved (rpg-planner 2026-12-23: split): the re-trace is AC 4 of TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS.
3. Docs, divergence and parity updated in the same change; hash change disclosed.
4. Any changed existing test expectation is my ruling (rpg-planner, #1045 7580614369); a loosening of a gate goes to the owner through the lead.

## Related Tickets
- TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES (the bug candidate)
- TCK-20261122-A-FLEEING-SUBJECT-KEEPS-FLEEING-AND-AN-ATTACKED-ONE-WEIGHS-FIGHTING-BACK (the rules text)
- TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT

## Related Docs
- docs/mechanics/04_strategic_cognition.md §1 (the resolved-objective sentence) and §4
- docs/world_rules/knowledge-agency/agency-decision.md AGENCY-07 and its amendments

## Related Stored Artifacts
- /mnt/data2/rpg-measure/o3prime_stage2_83a752cd/ and its designer_read

## Related Code Areas
- the strategic project/objective lifecycle (src/systems/strategic_systems/intelligence.py, src/core/strategic.py)
- tactical flight (src/engine/tactical.py, src/engine/tactical_threat.py)

## Assumptions / Open Questions
- Whether (a) alone removes the flip, or (b) is needed too. Both are in scope; the scenarios decide.

## Durable state, lifecycle and clocks
Objective status, an existing typed field, is read before an objective gives direction (ruling below). Any flight-hold state must be typed, with a lifecycle that ends when the threat ends.

2026-12-23, rpg-planner ruling: A RESOLVED or FAILED objective gives no direction. Its project advances or completes in the same pass, except a fatigue project whose body is lodged: it stays ACTIVE until the rest ends, and leaving unrested makes the objective ACTIVE again (or ends the project if the bed is gone). No new field.

## Problem
A RESOLVED or FAILED objective kept giving direction, so a decided flight was pulled back toward the finished goal.

## Approach
A finished objective gives no direction; its project advances or completes in the same pass (a lodged fatigue project stays until the rest ends). No new field.

## Revert Path
Revert the squash commit. No stored data or content changes shape.

## Implementation Notes
- Note for the cognition milestone: COMBAT_RETREAT reads faction hostility only, so a predator never starts it (`src/ai/goals/scorers.py`, `scorers_support.py`; read, not executed). A1 therefore asserts on movement mode and flight reasons, not on a retreat project (rpg-planner, 2026-12-23).
- A3 counts a cycle only for a stop made while the predator is within THREAT_RANGE or closing; a stop beyond that ends the flight (rpg-planner, 2026-12-23).

## Test Summary

q359 (change 2's run, base = this branch's head) showed `test_lodged_in_stays_in_the_apply_path` red on this change: `_continue_lodged_rest` read `lodged_in` into a local of the same name, which the guard matches by text (it is about writes; the guard is unchanged). Fixed by renaming the local. q342 and q346 did not show it because their test scope was the files naming a changed module, and this guard names none. The final kit on this change runs all of `tests/unit` and `tests/integration`.

No final kit ran: the rules changed on 2026-12-24 (#1093 8024911069). PR check q394 at 4c2182c1a (default flags, real kernel): scenario file 68 passed, 16 strict xfails; control `test_a4_control_an_active_goal_does_pull` 6 of 6; `test_a4_a_finished_goal_gives_the_same_run_wherever_it_points` 24 of 24; 67 unit files and the two starving-subject integration files 961 passed, 2 skipped, 2 xfailed. The `@slow`-marked tests in `tests/mechanic_scenarios` were not run beyond that one file. The goblin gap-6 direction cases also pass on the base and prove nothing.

Review item 4 (a kernel case for the walk back) was not reachable: a hit in bed does not take a lodger out (q400), and a hungry lodger stays in bed, here (q403) and on main (q404). The cases were removed; the walk back is covered by the `place_leavers` unit tests only (TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD).

## Files Changed
- src/core/strategic.py, src/engine/lodging.py, src/engine/tactical_objective.py, src/engine/tactical_rest.py, src/systems/strategic_systems/intelligence.py
- tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py, tests/unit (finished-objective tests, one allowlist, one characterisation), two integration files
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md, docs/parity_ledger/strategic_cognition.yaml

## Completion Summary
Finished goals no longer pull a fleeing subject. The flight hold itself is not in this change: the owner put it in the scored brain's first slice (#1093 8025134361); its two tickets stay in todos.
