---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261205-A-RAIDER-BUYS-A-SECOND-INN-MEAL-AT-HUNGER-24
phase: open
date: 2026-12-05
tags: []
---

# TCK-20261205-A-RAIDER-BUYS-A-SECOND-INN-MEAL-AT-HUNGER-24

## Title
A body buys a second paid inn meal ten ticks after its first, at hunger 24, far below every line that starts eating

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Found by lane B's corpse isolate read on 2026-12-05 (S9 #1045 7439384107, log sha256 25890a1a…, kit v6 at evidence/caravan-guards-kit 21e807776). The setup is crowded_frontier seed 45, raider 27 (a goblin with 10 gold), isolated with 3 dead pins, hunger 80, 300 ticks. The run is identical on main 19043cc2b and on the caravan branch 6011d7d39.

The raider buys the inn's 5-gold meal twice, both times standing at (24, 39), beside inn 20003 at (23, 39):
- t34: hunger 83.3 → 23.4.
- t44: hunger 24.3 → 0.0 (−60, clamped at 0).

The second meal wastes 36 of its 60 recovery points plus 5 gold. Observed (executed); cause not read.

rpg-designer ruled it a likely defect (P3; inspected on origin/main only):
- can_use_inn_meal (src/ai/.../appraisal.py:96) is a diet gate only, with no hunger gate, by design. So the lower gate has to come from the eat decision.
- Every eating start line found is far above 24: routine.py:27 hunger > 50, intake.py:57 > 60, work_queue.py:102 > 80.
- A second paid meal at 24 most likely means one of two things: the first EAT task does not end once its meal is consumed (it runs on towards hunger 0), or the inn serves again within the same visit.

## Scope
1. Find out why the second meal is bought, by reading the code and, if needed, a small read under its own S9. Possible causes: the EAT task outliving its meal; the inn serving twice in one visit; an eat start line that is crossed at 24.
2. Rule (rpg-designer): a paid meal is bought only while the eater is above the same need line that starts eating. An eat task ends after one meal unless that line still holds.
3. A regression test: one hungry body with enough gold for two meals, beside an inn, buys exactly one meal unless it is hungry again past the start line.
4. Side question for the same ticket (designer): the start lines 50, 60 and 80 are three different hard-coded numbers in src. Decide whether three lines are intended, and move them to data/ (sim settings belong in data files).

## Out of Scope
- Inn pricing and the meal size (SURV-06).
- The inn bed double charge, a separate ticket: TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD.

## Acceptance Criteria
- The cause is named, with the code path.
- Under the fixed rule, a body beside an inn with gold for several meals buys at most one meal per crossing of the eating start line, with a test.
- The start-line question is answered. Any value that moves into data/ keeps its current value, or the change goes to the owner as a value change.
- Food-touching fix: the 11-19 per-day hunger rows are produced before merge (standing rule).

## Related Tickets
- TCK-20261031-AN-INN-BED-IS-CHARGED-TWICE-PER-HOLD (same shape: a paid inn service charged twice)
- TCK-20261029-A-BROKE-HUNGRY-SUBJECT-NEVER-EARNS-SO-THE-FREE-MEAL-CANNOT-GO (inn meal path)
- TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION (where it was found)

## Related Docs
- docs/mechanics/03_economic_laws.md
- docs/plans/systemic_world/v1_disclosure.md (N1: the inn's 5-gold meal)
- docs/guidelines/intentional_divergences.md 2.151 and 2.102 (inn meal and wage)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/caravanguards/iso_out/ (cells ..._eats_s45_54_40_iso.json; the set hashes to 3ef6f56e)

## Related Code Areas
- can_use_inn_meal (appraisal.py:96); action_router.py:36 service_building "EAT"; building_services.service_delta / service_terms("EAT")
- The eat start lines: routine.py:27, intake.py:57, work_queue.py:102

## Assumptions / Open Questions
- Line numbers are from origin/main on 2026-12-05; re-check before acting.
- Priority: economy depth comes after the RPG core (owner 11-24), so this does not take a slot from levelling or combat work.

## Durable state, lifecycle and clocks
The eat task's lifecycle (when it ends) is the likely subject. No new durable state is expected.

## Problem
A body with gold buys a second paid meal at hunger 24, ten ticks after the first. That wastes food recovery and gold.

## Approach
Name the cause first. Then gate the paid meal on the eating start line and end the eat task after one meal, with a test.

## Revert Path
Revert the fix commit. The behaviour goes back to buying meals without a hunger gate.

## Implementation Notes
Built with TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (divergence 2.381). Not closed.

Cause: the meal did not end the visit. The hunger project stayed, and the arrival step ends it as fed only below the need floor of
20, so the body was served again in the same visit. The inn meal now completes the current hunger project at that inn.

The start lines 50, 60 and 80 only set urgency or queue order and start no meal; nothing was moved.

## Test Summary
`test_a_meal_takes_time`: `test_a_visit_to_an_inn_is_one_meal` and
`test_a_body_still_hungry_after_its_visit_chooses_again_and_eats_a_second_meal`.

## Files Changed
See TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME.

## Completion Summary
Per acceptance criterion:
1. Cause named with the code path: **met** (above).
2. At most one meal per crossing of the eating start line: **not met as written**. It holds as one meal per visit (per hunger
   project). In the scene a guard at hunger 83 bought a meal, its visit ended, and about 20 ticks later it chose hunger again at
   about 24 (above the floor of 20) and bought a second one, wasting about 36 relief. The designer's ruling of 2027-01-02 allows
   this: after each meal the body asks again whether it is hungry enough to begin; no number moves and no rule is made for inns.
3. Start-line question answered: **met**; no value moved.
4. Per-day hunger rows before merge: **not done**.
