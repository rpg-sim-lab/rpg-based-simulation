---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL
phase: done
date: 2026-12-13
tags: []
---

# TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL

## Title
Eighty-nine bodies in the gate worlds stay at maximum hunger for more than 1,500 ticks without a meal

## Status
DONE

## Disposition
DUPLICATE

## Disposition Rationale
Same cause as TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT, which carries it on. In daily run 53211483095 (code 5612b462eb) 71 bodies stood at hunger 95 or more for over 1,500 ticks without a meal: 31 spiders, 31 wolves, 6 small plant eaters, 3 goblins and no human; many of the hunters knew no way to food. The plant eaters are to be read again after #1547.

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src none in the trace stage; layers 1

## Request Summary
Filed by rpg-planner on 2026-12-13 from testing-planner's finding on the daily gate (issue #1097, run 49025027723, head f737a204d, 5,000 ticks).
Gate row V9 (a living body at hunger 95 or more for over K = 1,500 ticks with no meal) fails in 14 of the 15 world and seed cells: 89 bodies.
V9 was added by #1101 and has no owning ticket. #1107 (a starving body widens its search) was meant to bring it to 0 in crowded_frontier; it did not.

The issue prints at most 5 bodies per cell, so 53 of the 89 are listed (read from the issue, nothing executed):

| Kind | Listed | Never had an accepted meal transfer |
|---|---|---|
| human | 21 | 19 |
| wolf | 10 | 10 |
| orc | 9 | 9 |
| spider | 8 | 8 |
| goblin | 4 | 3 |
| small_plant_eater | 1 | 1 |

Two shapes stand out, both unproven as to cause:
1. Humans, in all three worlds: hungry from about tick 1,900 and still waiting at tick 5,000, with 0 to 6 searched cells remembered. They neither eat nor search.
2. Orcs, spiders and some wolves: 16 to 79 searched cells remembered. They search and find nothing.
Most are still alive at the end: 3,100 ticks at maximum hunger does not kill them.

2026-12-25 (rpg-planner, daily batch run 51674504298 at d1641d699; food rows are taken when hunger reaches 95, 247 to 4,392 ticks before the death; no food place was in reach in any of them; read from the records, nothing run): human 33 (generated_frontier_3_42 s43, dies t3838, never ate): it knew no way to eat, while the world offered INN_MEAL, BUY and WORK_SHIFT; human 3 (sandbox_world s43, t2803, never ate): it knew an inn 55 tiles away, out of reach. Spiders 71 and 37 (frontier_marches s42, s43) and wolf 5 (highland_traverse s43) never ate and had no way to eat at all; spiders 51 and 37 (generated_frontier_3_42 s43) never ate and could only hunt.

2026-12-28 (rpg-planner, daily batch run 52174106328 at e674c1aae): one cause of the first shape is found: a body with the price of a meal that knows a workplace and no inn works on and never searches. Owned by TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD.

## Scope
1. Trace first, no src change. On the head that holds the day/night PR and the recover fix (TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE), list every V9 body, not only five per cell.
2. For each listed human and one body of each other kind, report the project and step held while starving, which ways to eat were open, why each was not taken, and why starvation damage did not end the wait.
3. Group the bodies by cause. Each cause becomes a fix ticket here or is linked to an open one.
4. Say whether V9's K and the starving damage agree with SURV-02 (staged starvation).

5. Added 2026-12-24 by rpg-planner: include the unresolved crossings of the hunger kit (a body reaches hunger 95 and has no backed meal after it). Read from the table of q92 (rpg-measure/leash-r1/hunger_rows_v2/table.out, sha256 4b3e1110, base f5eabfcb3, 7,200 ticks), equal on base and head: urban_political has 13 humans at seed 123 and 10 at seed 456, with 0 starvation deaths. It is an older main; count again before tracing.

## Out of Scope
- Changing K, the starving line or the damage rate to make the row pass.
- The V3 rows (TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS).

## Acceptance Criteria
- Every V9 body on the traced head has a cause read from an executed trace.
- Each cause is owned by a ticket.
- V9 becomes a required gate row once the count is 0 or every remaining body is owned.

## Related Tickets
- TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (V9 and its ruling: optional until 0)
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (#1107)
- TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT (the wolves)
- TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS

## Related Docs
- docs/world_rules/life-body/survival-needs.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/engine/starvation.py
- src/ai/goals/scorers.py
- config/simulation_quality/starvation_watch.yaml

## Assumptions / Open Questions
- The issue text was read, the run was not repeated. Bodies beyond the five shown per cell are not known.

## Durable state, lifecycle and clocks
None in the trace stage.

## Problem
Many bodies stay at maximum hunger for most of a run without eating, so hunger neither drives them to food nor ends them.

## Approach
Trace by body first, group by cause, then fix per cause.

## Revert Path
The trace stage changes no source.

## Implementation Notes
**2026-12-28: takes over the leftovers of TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-... (closed):** V9 is still optional and becomes required once it drops to 0; `meal_eaten` and `body_died` are INFO events that are lost under pressure while the hunger penalties stay.
**2026-12-28: takes in TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS** (closed). The two rows it was filed for were read and are not starvation deaths. What is left are rows that come and go. Disclosure row G4 names this ticket as owner, so change that line too. Carry over: Orc 37, small plant eater 52, goblin 28, wolf 46, spider 35; the doubt whether a hunt attempt is counted at all.
**2026-12-28: takes in TCK-20261121-A-SMALL-PLANT-EATER-STARVES-IN-FRONTIER-LIVING-WORLD-WITHOUT-TRYING-TO-FORAGE** (closed). The row vanished later and its cause was never read. It is the same question: why a starving body does not use a way that exists. Carry over: The example: small plant eater 55, foraging never tried.
- 2026-12-22 (rpg-planner), read from issue #1097 (scheduled run 50809376361, head d7e2567c0, before #1203): V9 fails in 12 of 15 cells, 56 bodies (89 in 14 cells on 2026-12-13). urban_political/43 is a cell outside the known entry (human 27, open since t3101, 1 searched cell remembered), so it is unowned and red. The known entry (tools/test_architecture/rpg_gate_known.yaml) is extended from 2026-12-27 to 2027-01-17 for the same 14 cells; urban_political/43 stays red and the trace waits for M1 to close (owner, #1093 7947128948).
- 2026-12-22 (rpg-planner), read from the scheduled run 51061886588 (head 5558e3d30, after #1203): V9 fails in 14 of 15 cells, 60 bodies. urban_political/45 (human 16, open since t3101) and urban_political/46 (humans 23 and 5, open since t1901 and later) are new against the run before; both are inside the known entry. urban_political/43 stays the one unowned cell. The trace waits for M1 to close, as above.

Nothing was built (closed 2027-01-02).

## Test Summary
No tests run for this close: code and recorded runs were read.

## Files Changed
This ticket.

## Completion Summary
Closed without a build. Same cause as TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT, which carries it on. In daily run 53211483095 (code 5612b462eb) 71 bodies stood at hunger 95 or more for over 1,500 ticks without a meal: 31 spiders, 31 wolves, 6 small plant eaters, 3 goblins and no human; many of the hunters knew no way to food. The plant eaters are to be read again after #1547.

## Carried From Closed Tickets
- Carries TCK-20261103-BROKE-HUNGRY-WORKERS-STILL-TAKE-NO-SHIFT-ON-MAIN: report why broke, hungry frontier workers take no shift while ways are open (the three counts, marked read or inferred) and get rpg-designer's ruling; no hot-loop change for counts.
- Carries TCK-20261109-A-CROWDED-HERO-STARVES-WITH-NO-WAY-TRIED-AFTER-ITS-LAST-MEAL: name why crowded_frontier seed 45 hero 31 starved with no way tried after its last meal (its old gate exception is already removed).
