---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS

## Title
A decided flight holds while the same threat holds (invariant A3, flight Step A change 2)

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 6; src 1-150; layers 2

## Request Summary
Split from TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (rpg-planner, 2026-12-23): that ticket ships the finished-objective rule, this one the flight hold. Owner point 3 (#715 7076096298): flight holds once decided.

## Scope
1. Wake after a flight leg: a body whose `FLIGHT_REASONS` leg ends is decided again, so no gap waits for the cadence. FLIGHT moves only; LEASH_RETURN is out (a home walk); a zero-length leg does not wake the brain, so a cornered body keeps its cadence.
2. Hold: a body already in a started flight keeps fleeing while the SAME predator is perceived and its last step closed the distance, also beyond THREAT_RANGE. It ends when that predator stops closing with no term holding, or is no longer perceived.
3. Limits: starting a flight is unchanged; no edit to `present_threat_terms`, THREAT_RANGE or the need rules (A5, `need_yields`); no new constant if the existing closing window serves; no new durable field. `tactical_flight_guard.py` may be edited for the hold only. If "started flight from this predator" cannot be read from the task the body already holds, stop and bring rpg-planner the options.
4. Control: with the hold removed, goblin 43 and 49 are red.
5. AGENCY-07 evidence line, ch04 limits sentence, divergence, parity, `kernel.md` Sticky-Task Law for the wake.
6. The re-trace on the motive kit (R7 no-decision PASS in NEW s42/s45, R6 NEW at most 2x BASE) with its own S9: it judges both changes.

## Out of Scope
The finished-objective rule (TCK-20261122, change 1). Fighting back. Kind-specific logic.

## Acceptance Criteria
1. A3 holds in all 6 cases of tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py, and the strict xfail marks change 1 left come off.
2. Each mechanism fails on its control.
3. small_plant_eater seed 45, tick 42 (19-tick gap, decision due after 9) has a named cause.
4. The re-trace passes R7 and R6.
5. Docs, divergence and parity updated; hash change disclosed. Any changed existing test expectation is my ruling (rpg-planner, #1045 7580614369); a loosening of a gate goes to the owner through the lead.

## Related Tickets
TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-07); docs/engine/kernel.md

## Related Stored Artifacts
agent-working/staging_artifacts/TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT/plan.md (change 2 sections); /mnt/data2/rpg-measure/flight-step0/out_probe1/probe.out and out_resume1/resume.out

## Related Code Areas
src/engine/candidate_selector.py, src/engine/executor.py, src/engine/worker_logic.py, src/engine/tactical_flight_guard.py

## Assumptions / Open Questions
- Open cause: small_plant_eater 45 t42.
- To confirm from rows: no other threat term held at goblin 43 t38 and 49 t58 (read: CLOSING and TARGETED are bounded by THREAT_RANGE).
- Whether ending the move and deciding can be one update at both dispatchers.
- Design-fit review covers the wake and the hold before any src.

## Durable state, lifecycle and clocks
None new. The hold reads the task the body already holds; it ends with the flight.

## Problem
A flight stops and restarts while the predator keeps coming: the brain waits for its cadence after each leg, and beyond distance 4 a closing predator is no threat term.

## Approach
Wake the brain when a flight leg ends; keep a started flight while the same predator closes.

## Revert Path
Revert the PR; no stored field changes.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Only two cases, small plant eater 43 and 45, are still xfail. Best looked at together with M1. Keep in mind: Drop scope 6, the re-trace.

On the scored-brain branch (TCK-20261209, step 20, head eaf6918cb), A3 goblin-43 and goblin-49 XPASS. Their strict xfail markers stay: the row counts
only a flight that stops and later resumes, so it does not show that the flight lasted as long as the threat. All four marked rows remain listed
(goblin-43, goblin-49, small_plant_eater-43, small_plant_eater-45). goblin-42, unmarked, is red on that branch (no reason, no action at ticks 64-66).

Later on that branch (rpg-planner ruling after step 21): the row also fails a flight that ends while the perceived pursuer took a recent step closer
(ch04), whether or not it resumes, for all seeds. goblin-49's marker is removed (it flies from tick 49 to the end of the window, tick 80; read off the
step 21 trail). goblin-43 keeps its marker and is expected red: its flight runs from tick 29 to 76 and ticks 77 to 80 carry no reason while the wolf
still steps closer. goblin-43, small_plant_eater-43 and small_plant_eater-45 remain listed. The strengthened row is not run yet.

## Test Summary

## Files Changed

## Completion Summary

## Closes With
Closes with TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, with scored brain PR 2, approved #1093 8067514804.

**Checked 2026-12-26 on main 19770e06f (rpg-planner): stays open** for the two known failures (small_plant_eater, seeds 43 and 45) and the cause at seed 45, tick 42. The re-trace of R6 and R7 is dropped (#1093 8024911069).
