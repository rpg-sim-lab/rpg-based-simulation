---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS
phase: open
date: 2026-11-30
tags: [combat]
---

# TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS

## Title
A safety retreat holds its tile or steps between two tiles while it's hit, instead of getting away; the cause is to be reproduced

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30. HARD, to reproduce. Split by the designer (R3, drafts/rpg-designer-newborn-flee-ruling.md 7b668cf8) from TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS finding 2. Queued after that ticket.

Two shapes, from the pre-3b traces (recounted by the designer, executed; not re-run on 3b's code):
- main 39 holds SAFETY_PRESSURE_RETREAT on (41,32) from t132, 1 tile from hostile 33, hp 40 to 8, with no decision change seen.
- calib 39 and 40 step between two tiles with hostiles closing and hitting.

Causes are INFERRED, so the first step is an executed read.

Overlap scan (search_docs and graphify: retreat does not escape, flight with no destination, held flight; todos): TCK-20261019-RETREAT-DESTINATION-NEEDS-A-REGION-WOUNDED-SUBJECTS-IN-UNCLAIMED-SPACE-CANNOT-FLEE (no region), TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT, TCK-20261021-FLIGHT-OSCILLATION-COUNTS-NO-DECISION-TICKS-AND-A-CORNERED-SUBJECT-HOLDS, TCK-20261021-TWO-SUBJECTS-HOLD-A-MUTUAL-THREATENING-FLEE-STANDOFF and TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN are neighbours. None names this shape. The read must say if one of them is the cause; then this closes into it.

## Scope
1. Executed read on main after 3b, of the two shapes' scenario (host slot; ask rpg-planner). Per tick, for the held retreater: the navigation target; whether the brain ran; what `retreat_destination` returned (each candidate and refusal); what `flight_weighs_free_swing` did; the movement failure reason.
2. The fix, by rules fixed before the read:
   - (a) No destination (own tile held), or a destination equal to its own tile: the ruling already made for panic applies ("a flight with no destination is not flight", tactical.py near line 270, divergence 2.114). The SAFETY_PRESSURE_RETREAT branch doesn't take it, and the tick falls through to the branches below.
   - (b) A destination but no distance made: no law yet. Report, and the designer rules (re-decide a failing flight, or fix the step choice). A wake for a held flight is decision-32 territory: owner-confirm.
   - (c) `flight_weighs_free_swing` refused the step: its own law; a FINDING to the designer, no change.
3. Tests for what the read finds, with a living-body control.

## Out of Scope
- The newborn wake (R2, its own ticket), parents defending young, and predation balance.
- Any wake on a hit (TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET, parked by the owner).

## Acceptance Criteria
- The read names, per shape, which of (a), (b) or (c) it is (executed, output cited), or the shape doesn't reproduce on main after 3b and this closes as NOT REPRODUCING.
- Fixed as ruled, with tests; tests/mechanic_scenarios, the touched domains and the checkpoint/digest tests by name green. Kernel pins: any moved output reported with its cause. A repin is an owner ask.

## Related Tickets
- TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (3b, #1024)
- the neighbours in the overlap scan

## Related Docs
- docs/guidelines/intentional_divergences.md 2.76, 2.114, 2.156, 2.200; docs/engine/contracts/tactical_contract.md section 4; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-newborn-flee-ruling.md (7b668cf8), /mnt/data2/rpg-measure/m1close/newborn_deaths_calibration_diagnosis.md (7522a687)

## Related Code Areas
- src/engine/tactical.py (SAFETY_PRESSURE_RETREAT), src/engine/tactical_destinations.py (retreat_destination), src/engine/tactical_flight_guard.py, src/engine/tactical_avoid.py (_retreat)

## Assumptions / Open Questions
- A hit body standing under a held flight for >= 3 hits in 30 t is the shape the 3b own-job counts as FC-3 (the designer's definition). Its rows are evidence here if they show it.
- Its M1 place is the owner's. The default is after the newborn ticket.

## Durable state, lifecycle and clocks
- No new state expected; to be stated at plan time.

## Implementation Notes
- 2026-11-30, executed read (main 56b538ac6, script 973d46f3, launcher 4e5d009d, S9 #715 7272552120 with amendment 7272554713; out_1, wrapped hash = plain hash ef6b18ec): class (b) for both newborns; rule (a) 0 ticks, rule (c) 0 ticks.
- Cause (designer ruling 9663f631): a missing arrival end, not a failing step. `arrived_in_area` ends KEEP_DISTANCE, FLEE_THREAT, AVOID_HOSTILE and PANIC_RETREAT on arrival (2.113, 2.114) but not SAFETY_PRESSURE_RETREAT, which is in FLIGHT_REASONS; a held move runs no brain.
- Fix: `SAFETY_PRESSURE_RETREAT` joins the within-a-tile group of `arrived_in_area` (src/engine/candidate_selector.py, one line). Bug Fix; divergence 2.254 (provisional) and 2.113 amended. This ticket carries NO gameplay change: the ab05828b rule (a) change and its tests are withdrawn.
- PINNED EXPECTATION CHANGED BY THE FIX, PENDING THE OWNER: in tests/unit/engine/test_move_completes_on_arriving_in_its_area.py the row `SAFETY_PRESSURE_RETREAT` was listed in `test_a_move_without_an_area_is_not_ended_by_standing_near_its_point` ("a move without an area is not ended by standing near its point"). The fix makes that row false, so I removed it from that list and added it to the within-a-tile group. The row pinned "no area"; whether it was a choice or an omission is with the designer (the closed 2.113 ticket never names the reason), and the removal needs the owner's yes before it can land. No push until then.

## Test Summary

## Files Changed

## Completion Summary
