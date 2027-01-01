---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
date: 2027-01-01
tags: []
---
# Plan: a creature knows what land costs it

One PR, three tickets, one commit per ticket, in this order: TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE, TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT, TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER.
In play: a creature no longer stands and dies on land that hurts it, and does not go there for something that is not worth it. A kind at home there is not bothered.
Decided: #1093 8152485659 (big plan, change 6, "Land that hurts is left"); BODY-08; ENV-08; batching rpg-private#2 8283263482. Values: rpg-designer, 2027-01-01.

## Read on main b599de692 (read, nothing run unless said)
- One price exists: `hazard_rate(region, entity)` in `src/content_semantics/land_hazard.py`, read by the drain and by the rest tile search. A level 1.0 region takes a whole health bar in 1,200 ticks; level 2 in 600.
- The route search weighs move cost only. No goal knows what its target's land does.
- Only recover and sleep take a body off such land, and only once they have started.
- No place record stores a hazard (a limit recorded in ch04).
- All goal scores pass one function, `_rank_tier5_candidates`, and a goal needs 20 to win (`TIER5_WINNER_UTILITY_FLOOR`).

## Step 1: tolerance (ticket 1)
- `hazard_tolerance` on the species row: hazard kind -> share of the damage (0, 0.5; a kind not named takes 1). `hazard_rate` multiplies by it. The faction field `hazard_immunities`, its service method, its schema and settings entries, and its rows go. The kernel spec line that says `body_models.hazard_tolerance` is corrected.
- NATURAL_TERRAIN: human, elf, dwarf 0.5; wolf, spider, goblin, orc, lizardfolk, small_plant_eater, spirit, troll, slime, dragonkin 0. UNDEAD_CORRUPTION: undead 0. ARCANE_CORRUPTION: spirit, dragonkin 0; elf 0.5.
- Nobody's home may harm him. Counted (executed: every start group of the 24 shipped worlds, 241 groups, against the table): exactly three homes fail, all three already named by the designer: `bandit_road` at level 2 (dungeon_crawl), `moon_cave` (generated_frontier_3_42, simq_scale_stress_seed42), `sacred_grove` (frontier_extended, simq_scale_stress_seed42). They change in the world modules: bandit_road 0, sacred_grove 0, a small level 0 region in the cave where its four mages start and the cave around it 4 -> 1. A test keeps the count at zero for every shipped world; test arenas are exempt by name.
- Moved results: four resolved worlds are generated again. Other worlds move too wherever a body's species and its faction disagreed (a human bandit away from home). Each moved pin is recorded again only after its first differing tick is shown.

## Step 2: leaving (ticket 2)
One function, `land_cost(entity, state, target)`, in a new module of `src/engine/`, built on `hazard_rate` only. It answers: how much of the health this body has left would this goal take?
- Ticks counted: the steps of the straight way to the target over land the body stands on or sees, at its own pace, plus `stay_ticks` when the land of the target itself hurts.
- cost = `health_weight` x min(1, health lost / health now), on the same scale and with the same weight as the recover bid (80, read from there, not written twice). `stay_ticks` is one number in data (first value 300, three hours).
- What a body may know: the land under it, land within its sight, and the land of a place it perceives or remembers (the target). Land between that it does not see is not priced. As for the rest tile today, the level is read as it is now; the limit in ch04 stays and is named there.
- Where it enters, once: in `_rank_tier5_candidates`, every candidate's score is lowered by its cost. So the same goal has the same price before it is chosen, while it is active, and on the land itself.
- Leaving is a new goal, `leave_land`. It is offered only to a body whose land takes health from it, and its score is the winner floor itself: the weakest goal that can win. It wins when nothing else is worth its harm, or when there is no other goal (the goblins with no goal). It needs no pull of its own that grows with the danger: the danger already lowers every other goal. This is why a body that crosses such land for food does not turn back at the edge and come again: food is worth the same on both sides of the edge.
- Its target is the nearest harmless tile within the rest search, else the nearest harmless place it knows: the search of `rest_tile.py`, made public, not copied. It ends when the land under the body takes nothing.
- Nothing known that is harmless: no goal, the body goes on as today (said in the docs).
- No saved field, no random draw, no kind named, no special case for a role. A decided flight and a collapse are not goals of this pass and are not touched.
- Event: `left_harmful_land` when the goal ends, once. SimQ cannot see whether leaving was wise; no score.

Worked numbers (paper): human on level 2, tolerance 0.5, full health: 1,200 ticks to death. Crossing for 60 ticks costs 4 points, a job there 20 to 24, at a third of its health about 70. A human on level 4 arcane land: a job there costs 80. A goblin in its camp: 0.

## Step 3: the fight moves (ticket 3, last)
- First on today's main, after steps 1 and 2: does a BRACKETING, INTERCEPTING or REGROUP step still carry a body onto land that hurts it, in a small real-kernel scene with a safe step beside it? If not: close with that evidence.
- If yes: the choice between steps asks the same price. No exemption for a fight (designer, 2026-10-31).
- No code in the tactical files, `danger_reading.py`, `legality.py`, `movement.py` or the movement phase before rpg-planner's swing PR is on main. Steps 1 and 2 need none of them.
- Its second finding (a group fights on after its leader left) is not this batch: an own ticket, or #1489 if that covers it.

## Checks
- Scene through the shared runner: a human and a goblin on the same land, control the same land at level 0. The human leaves by its own choice, the goblin stays. A hungry human with food in reach on it goes and eats (strong enough goal). A body that crosses does not turn back.
- Unit: table rows, home rule over every shipped world, the cost at full and low health, unseen land is not priced, no place known.
- CI, one fresh review, design-fit on this plan and on the finished diff. No whole-world run.
- Watch in the daily report: deaths by land per kind. Wrong if bandits, wardens or mages die of it more than once or twice in a run, or if bodies starve beside food on bad land.
- Docs: ch05 hazard, ch04 goals and the limit, ENV-08 and ENV-02 notes, H1 row of the v1 disclosure, ledger, divergences 2.370 to 2.372 (2.373, 2.374 spare).

## Left out
Choosing a way around harmful land (the route search stays as it is); comparing two places of one goal by their land (the nearest still wins, then the whole goal is priced); new hazards; balance of levels.

## Questions for rpg-planner
1. Lowering every candidate in `_rank_tier5_candidates`: are the adventure routes (the other score scale) and the fight projects to be priced too, or only this pass? My proposal: only this pass now.
2. Leaving at the winner floor: an active goal is defended by its interruption resistance, so a weak goal on bad land may hold on a little longer. Acceptable as it is?
3. May step 1 and 2 start while your swing PR is open?
