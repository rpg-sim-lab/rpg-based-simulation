---
status: historical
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
Decided: #1093 8152485659 (big plan, change 6, "Land that hurts is left"); BODY-08; ENV-08; batching rpg-private#2 8283263482. Values: rpg-designer, 2027-01-01. Core, the three open questions and points a to e: rpg-planner, 2027-01-01.

## Read on main b599de692 (read, nothing run unless said)
- One price exists: `hazard_rate(region, entity)` in `src/content_semantics/land_hazard.py`, read by the drain and by the rest tile search. A level 1.0 region takes a whole health bar in 1,200 ticks; level 2 in 600.
- The route search weighs move cost only. No goal knows what its target's land does.
- Only recover and sleep take a body off such land, and only once they have started.
- No place record stores a hazard (a limit recorded in ch04).
- All goal scores pass one function, `_rank_tier5_candidates`, and a goal needs 20 to win (`TIER5_WINNER_UTILITY_FLOOR`).

## Step 1: tolerance (ticket 1)
- `hazard_tolerance` on the species row: hazard kind -> share of the damage (0, 0.5; a kind not named takes 1). `hazard_rate` multiplies by it. The faction field `hazard_immunities`, its service method, its schema and settings entries, and its rows go. The kernel spec line that says `body_models.hazard_tolerance` is corrected.
- NATURAL_TERRAIN: human, elf, dwarf 0.5; wolf, spider, goblin, orc, lizardfolk, small_plant_eater, spirit, troll, slime, dragonkin 0. UNDEAD_CORRUPTION: undead 0. ARCANE_CORRUPTION: spirit, dragonkin 0; elf 0.5.
- Nobody's home may harm him. Counted (executed: every start group of the 24 shipped worlds, 241 groups, against the table): exactly three homes fail, all three already named by the designer: `bandit_road` at level 2 (dungeon_crawl), `moon_cave` (generated_frontier_3_42, simq_scale_stress_seed42), `sacred_grove` (frontier_extended, simq_scale_stress_seed42). They change in the world modules: bandit_road 0, sacred_grove 0, a small level 0 region in the cave where its four mages start and the cave around it 4 -> 1. Counted by tile, a fourth one came up: the old mine lay over the west half of the grove, which now starts where the mine ends. A test keeps the count at zero for every shipped world; test arenas are exempt by name.
- Moved results: four resolved worlds are generated again. Other worlds move too wherever a body's species and its faction disagreed (a human bandit away from home). Each moved pin is recorded again only after its first differing tick is shown. The regeneration is a commit of its own: rpg-planner's strike branch changes founders too, and whoever merges second generates again, never by hand.

## Step 2: leaving (ticket 2)
One function, `land_cost(entity, state, target_pos, stay_ticks) -> float`, in a new module of `src/engine/`, built on `hazard_rate` only. It answers: how much of the health this body has left would this goal take?
- Ticks counted: the steps of the straight way to the target over land the body stands on or sees, at its own pace, plus the stay when the land of the target itself hurts.
- The stay is set by the scorer, which knows the act, as a typed `stay_ticks` on its `GoalScore`: the action row's ticks where the act has one (gathering, picking up, looting, a shift), none where the goal ends on arrival or only walks. Where the scorer sets nothing, the goal's own row gives it. It counts the ticks STILL TO COME: while the act runs, what is left of its action record. Else a body would start a shift, drop it after half, heal and come back.
- One data row per `GoalKind` (beside the stay lengths in `hazard_settings.yaml`): priced or not, and the default stay: 10 for a meal at a house, 300 (three hours) for the other acts without a row. The load stops when a kind has no row, so a new goal is never unpriced by accident.
- cost = `health_weight` x min(1, health lost / health now), on the same scale and with the same weight as the recover bid (80, read from there, not written twice).
- What a body may know: the land under it, land within its sight, and the land of a place it perceives or remembers (the target). Land between that it does not see is not priced. As for the rest tile today, the level is read as it is now; the limit in ch04 stays and is named there.
- Where it enters, once: in `_rank_tier5_candidates`, BEFORE the score modifiers, never below 0. Why before: the winner floor reads the score without the time of day (`floor_utility`), so a price taken off afterwards would not count at night, and a goal and its price must shrink together. The running goal is refreshed from the same list (`with_live_current_score`), so a goal has one price before it is chosen, while it runs, and on the land itself.
- Which goals are priced (every kind registered in `src/ai/goals/__init__.py`):

| goal | place when scored | priced |
|---|---|---|
| harvesting | the node | way + the node's ticks |
| hunger | food, house, or the step's place | way + that act; a search step: the way only |
| fatigue, recover | a bed or a rest tile | way + stay (a rest tile never hurts) |
| curiosity | the place | way + the look's own ticks (`look_ticks`); an exploring walk: the way only |
| own_land, guild_join, occupation_change | the place | the way only: they end on arrival |
| town_return, agreed_task, quest_pursuit, better_gear, strength, guild, resolve_blocker, social_contract | the place | way + stay |
| combat_engage | the enemy or the reported place | way + stay, like any goal |
| social | none | no; it has no place and can never win |
| any goal without a place | none | no; never the own tile plus a stay |
| combat_retreat | the town | NO: a flight never loses to the land it runs over |
| z_adventure_route | a place, or the node its id names; else none | way + stay when it has a place (its `utility` here is on the same scale as every goal; only that is priced, never `metadata["raw_score"]`) |
| leave_land | the harmless tile | NO: it is the way off |

- Not priced and named in ch04's limits: projects that do not come from this pass, and an adventure route without a place.
- Leaving is a new goal, `leave_land`, offered only to a body whose land takes health from it. Its score is exactly the winner floor (20). It is added AFTER the modifiers and the sort, in the last place, marked by a field on the score (`last_resort`), not by its kind. So it wins exactly when no other goal is worth its harm, or when there is no other goal (the goblins with no goal). The modifiers must not touch it: a boredom of 0.05 would already put it below the floor. There is no tie at 20: the other goal goes first. Without this rule a goal that counts little at this hour would lose on the land and win beside it, and the body would walk to and fro.
- It is never left out for want of a free project place: a body with three live projects is the one that would otherwise stay and die. One live `leave_land` project stands outside the capacity trims, as one hunger and one sleep project do (SURV-07), so the body keeps its walk off and drops no waiting project and no accepted contract for it. (Changed on 2027-01-02: a run showed that the trim removed the new project, the lowest score, although it was the current one.)
- It needs no pull that grows with the danger: the danger already lowers every other goal. A body that crosses such land for food does not turn back at the edge: food is worth the same on both sides of it.
- Against a running goal the ordinary margin stays (today 9), because it keeps a body at the edge from changing its mind every pass. So a running goal gives way once its priced score is below 11, not below 20. This holds for goals whose stored score is refreshed. A running adventure route or contract keeps its small raw score, so once unlocked it gives way as soon as its priced goal falls below 20. That is the better direction: ch04 says it and a row holds it. A test fails when a profile's margin reaches 20, since leaving could then never win. A fresh goal's lock holds a body up to 10 ticks more, a contract's up to 50 (a sixth of its health on level 4 land); accepted and named.
- The target of leaving is the nearest harmless tile within the rest search, else the nearest harmless place it knows: the search of `rest_tile.py`, made public, not copied. It has its own target id and the exact-tile rule: the walk ends ON the tile, since "arrived" is true one step short of it, still on the bad land. The id also joins the moving targets and the tile search's own memory, so the target does not jump. The goal ends (`_purpose_is_met`) when the land under the body takes nothing, as COMPLETED.
- Nothing known that is harmless: no goal, the body goes on as today (said in the docs).
- Saved: the `leave_land` project itself, one live record per body, with its boredom entry, like every goal. No new field on the body, no random draw, no kind named, no special case for a role. A decided flight and a collapse are not goals of this pass and are not touched.
- Event: `left_harmful_land` when the goal ends, once. SimQ cannot see whether leaving was wise; no score. The goal-choice trace shows the price as its own number.

Worked numbers (paper): human on level 2, tolerance 0.5, full health: 1,200 ticks to death. Crossing for 60 ticks costs 4 points, 300 ticks there 20 to 24, at a third of its health about 70. A human on level 4 arcane land: 300 ticks there cost 80. A goblin in its camp: 0.

Seams: `land_cost(entity, state, target_pos, stay_ticks) -> float`; `hazard_tolerance_of(entity, hazard_kind) -> float` in `land_hazard.py`, read from the warmed catalog's species row (a body without one takes 1); `harmless_tile_near(state, entity) -> Optional[Position]` in `rest_tile.py`, sharing its search; `GoalScore.stay_ticks` and `GoalScore.last_resort`. Hazard names and the range 0 to 1 are checked at load.

## Step 3: the fight moves (ticket 3, last)
- First on today's main, after steps 1 and 2: does a BRACKETING, INTERCEPTING or REGROUP step still carry a body onto land that hurts it, in a small real-kernel scene with a safe step beside it? If not: close with that evidence.
- If yes: the choice between steps asks the same price. No exemption for a fight (designer, 2026-10-31).
- No code in the tactical files, `danger_reading.py`, `legality.py`, `movement.py` or the movement phase before rpg-planner's swing PR is on main. Steps 1 and 2 need none of them.
- Its second finding (a group fights on after its leader left) is not this batch: an own ticket, or #1489 if that covers it.

## Checks
- Scene through the shared runner: a human and a goblin on the same land, control the same land at level 0. The human leaves by its own choice, the goblin stays. A hungry human with food in reach on it goes and eats (strong enough goal). A body that crosses does not turn back.
- Rows from the design read: a body that has been leaving for many passes still bids 20; full project places and it leaves; it stands on a harmless tile at the end; a shift started at the lowest health that allows it is finished, and the body does not go in and out.
- Row (rpg-planner): a held weak goal on level 2 land, tolerance 1: the body leaves before a third of its health is gone, or the report says what the numbers give.
- Rows: another goal at exactly 20 wins over leaving; a goal at night has the same answer on the land and beside it; a retreat over harmful land is chosen as without it; a search step pays the way only; a meal at a house pays 10 ticks.
- Unit: table rows, home rule over every shipped world, the cost at full and low health, unseen land is not priced, no place known.
- CI, one fresh review, design-fit on this plan and on the finished diff. No whole-world run.
- Watch in the daily report: deaths by land per kind. Wrong if bandits, wardens or mages die of it more than once or twice in a run, if bodies starve beside food on bad land, or if adventure routes lead onto it much more often.
- Readers of `hazard_immunities` that change with it: `test_corpus_diversity.py`, `test_own_peoples_places.py`, `test_spawn_monster_catalog_faction.py`, `test_regional_consequences.py`, `test_catalog.py`, `test_semantics.py`, the comment at `RegionState.hazard_kind`. `activity_settings.yaml` gets its row (1.0, 1.0).
- Docs: ch05 "Native Endurance" rewritten, ch04 winner rule, "No Free Place", switch margin and the limit, evidence lines of ENV-02, ENV-08 (two) and BODY-08, H1 row of the v1 disclosure, ledger, divergences 2.370 to 2.372 (2.373, 2.374 spare).

## Left out
Choosing a way around harmful land (the route search stays as it is); comparing two places of one goal by their land (the nearest still wins, then the whole goal is priced); new hazards; balance of levels.

## Answers of rpg-planner (2027-01-01)
Only this pass is priced now, an adventure route with a place included; resistance stays as it is; steps 1 and 2 may start before the swing PR is on main. He read this version and agreed to all four changed lines of the shared choice; next he reads `land_cost`, the pass and the switch rows in the finished diff.

## Design-fit
FIT_WITH_NOTES, seven changes, all taken in above: `design_fit_reply.md`.
Left as it is: a goal whose stay has no action record pays its whole stay as long as it lasts, so a body can leave such a stay and come back (watch). A hungry body can search bad land leg by leg (watch).
