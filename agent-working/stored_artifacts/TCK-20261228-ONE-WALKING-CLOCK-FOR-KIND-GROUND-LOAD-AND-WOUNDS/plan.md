---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS
artifact_type: plan
date: 2026-12-29
tags: []
---

# Implementation Plan

## Summary
A body already has a walking clock: `NavigationComponent.step_ready_tick`, a fraction of a tick that carries what is left over. Ground and the `injured` state feed it. This change adds the two missing factors, the body's kind and its load, and makes the clock the only place that says how long a tile takes. Nothing new is stored. No new record, no new field on a body, no change of the saved form.

## Decisions
1. **One function.** `step_ticks(entity, tile_cost)` in a new module `src/engine/walking_clock.py` replaces `body_states.step_cost`:
   `max(tile_cost x kind, 1.0) x load x wounds`, where `kind` is the row's walking ticks, `load` is 1.0 to 1.4 and `wounds` is the slowest held `pace` (as today, several states do not multiply).
   The one exception stays: with load 1.0 and no held state the result is `tile_cost x kind`, so a road's saving counts as it does today and lets a slow kind reach one tile a tick (troll on a road 0.5 x 1.75 = 0.875).
   A later way of going has its place already: a gait (running) multiplies the kind inside the brackets, a deliberate slowing (the careful step) multiplies outside like a held pace. Neither is added now.
   `own_pace(entity)` in the same module is `step_ticks(entity, 1.0)`: what a body knows about its own legs on plain ground. `body_states.py` keeps entering and leaving states and gives `held_pace(entity)`.
2. **Kind.** Species row field `walk_ticks` (float, > 0, required, so a kind without it fails at load), replacing the band `speed`, which nothing in the simulation reads: the field, its band list and its values go, and the content validator, which asks for the band, asks for the number instead. Values (rpg-designer): wolf, small_plant_eater, dragonkin 1; human, elf, goblin, lizardfolk, spider, spirit 1.25; orc, dwarf 1.5; undead, troll 1.75; slime 2. A body without a species (test bodies, no body in a compiled world) walks 1.0. The small plant eater walks at 1.25, not 1 (designer, 2026-12-29): at 1 a wolf could never catch it. Until running lands it is easier prey; the PR body says so.
3. **Load.** `load_factor(entity)`: capacity = (base 50 + 3 per point of strength above 5, never less than base) x size of the kind's body model (small 0.7, medium 1, large 1.6). Share = carried weight / capacity. Factor 1.0 up to a share of 0.25, then a straight line to 1.4 at a share of 1.0, never more. The numbers are one content record, `data/content/movement/walking_settings.yaml`, a one-record family like `pursuit_settings`. Weight = `InventoryService.calculate_total_weight` over the bag: worn and held items are references into the bag, so they are in it already and are **not** added again. A worn or held item that is not in the bag counts once too: rebuilt campaign survivors have their slots filled and no bag, and one conversion equips a sword without a bag entry. Strength is the same effective attribute the attack uses; today it is worked out inline there, so take it out into one helper that both call.
   The bag's own limit (`max_weight` 50) is not touched: carrying limits are out of scope. A small body with a full bag is simply at 1.4.
4. **Weights by sort of thing move to data.** Five numbers (armour 8, weapon 3, consumable 0.2, currency 0.001, other 1) become one content record beside the items, named for what it is (the weight of a sort of item), not for walking: bags and shops read it too. `CoreItemRegistry.bootstrap` is foundation code and cannot import content, so its callers hand the numbers in: on the catalog path from the record, on the older path without a catalog from the same record read by the same loader. No second set of numbers in code. `metadata.weight` of a single item still wins. The second table (`InteractionSystem.ITEM_WEIGHTS`, `get_weight`) has no caller: check with a search over src and tests, then delete it.
5. **The old copies end.** `LevelingService` returns the plain 10 as `move_cost` instead of deriving it from worn weight and agility (it must still write it: a saved body may hold 11.9); the survivor rebuild stops passing it on. The readiness gate (`verify_mover`) and the same question in the candidate selector stay as "a body that has just struck cannot step at once", with the field's plain 10, times weather and movement mode as today. So load counts once and agility no longer touches walking. The field `combat.move_cost` stays in the saved form, constant, and is removed with the next change of that form: **file nothing, write it in the hand-on note**; the planner files it. Movement mode factors are running's ticket (4c).
6. **Estimates use the body's own legs.** `need_pull.TICKS_PER_TILE` goes. `arrival_fraction`, `need_pull`, `hunger_pull`, `sleep_pull` and `step_travel_tiles` take `travel_ticks` and know nothing of pace. Tiles become ticks once, at the caller (goal scorers, tactical rest, work shift): tiles x `own_pace(entity)`. `step_travel_tiles` mixes tiles and the ticks of a shift: it returns ticks (`step_travel_ticks`), and nobody multiplies its result again. An estimate leaves out the ground, as today.
   The route search keeps weighing ground only: kind and load stretch every way alike.
7. **"Is it walking?" follows the clock.** Two windows ask "did it step within 3 ticks" (noise in `perception_signals`, the quarry in `tactical_approach`). A slow body on bad ground now takes 7 ticks for a tile, a slime 8, a loaded or hurt body more, and would read as standing still in the middle of a step. One small helper `is_walking(navigation, tick, window)`: stepped within the window, **or** the step's time still runs (`tick < step_ready_tick`). Both use it. It lives in `src/core` with no import of the catalog: the perception module is imported by the one that reads the kinds, so the clock's own module would close a circle. The checks "it stepped on the last tick" (`scheduler`, `tactical_hold`, `candidate_selector`) ask for an event and stay.
8. **A contested tile goes to the one who started first.** Started = `step_start(entity, tick)` = the carried clock value when it lies within the last tick, else the tick itself (the `base` that `_step_ready_tick` computes today: one function for both), minus the ticks it has waited, at most 5: `step start - min(wait_count, 5)`; the 5 is a value in the walking settings. `wait_count` is the ticks a body has been blocked since its last step, at whatever tile, so one that waited at A and turns to B brings its waiting along, because it has stood longest. No comparison of targets: a blocked walk clears its target when it plans anew, so the longest waiter would lose its credit. An old count of a body that gave up is worth 5 ticks at most and ends with its next step; accepted. The count is not reset here (the blocker rules and the work queue read it). Among bodies that have all waited 5 or more, the clock and then the id decide, no worse than today; a real order belongs to the ticket on queues at a crowded place. Smaller first; equal goes to the lower id, as today. It is used in the two places that give tiles away: the order in which the movement phase routes bodies (first routed claims) and the leftover claims in the occupancy phase. Sort in `route_movement_intent`, after the selection and its budget cut; put the finished updates back in ascending id, so nothing that walks them later changes its order. A body behind its leader in a column may now be routed first and find the tile taken: a unit row shows a column of two still moves on. Free swings depend on the order (a mover that has died strikes nobody later in the pass); that follows the same rule now. Yield and swap rules are unchanged (at equal priority nobody is pushed aside, #1093 7891135926).
9. **A refused step costs no time.** A step the occupancy phase refuses keeps today `step_ready_tick`, `last_moved_tick` and the stamina of a step that never happened. The refusal takes back exactly what that step charged, no flat amount: the step writes its own stamina cost on its update (transient, not saved) and the refusal reverses that number. The stamina change of a blow or a skill in the same tick stays; a body that was pushed aside or lodges out paid nothing and gets nothing. Position stamp, `moved_recently`, step time and the region the body never entered go too, the last position and the count of back-and-forth steps stay as before the step (or a refusal would wipe the memory of a loop), and the waiting count rises by exactly one instead of falling to zero. The occupancy phase then writes stamina: declare it in the access audit. Without it rule 8 would push the refused body back behind the next comer. It is a repair of its own kind and changes every crowded place, also without load or kind: the PR body names it.

## Steps
**Run 1: the clock.** Decisions 1 to 5 with unit tests; tuning literal rows.
**Run 2: what reads it.** Decisions 6 and 7 with unit tests; the plant eater's number.
**Run 3: the tile.** Decisions 8 and 9 with unit tests.
**Run 4: scene and words.** The scene; the existing scenes that count ticks of a walk; Bible chapter 02 section 8 and chapter 01's two lines, the attribute contract's two lines, chapter 03's inventory row (it states a stamina drain by weight the code never had); divergence 2.336; mechanisms rows (movement, readiness gate) and their pins.
Existing tests that state "one tile a tick" for a body of a kind: change the expected number only when the row explains it exactly, and list each in the ticket.

## Changes while building run 1
- A species row without `walk_ticks` raises `WalkTicksError` naming the kind, like a null sense profile: without it a non-strict load drops the species silently.
- The item table keeps the sort weights it was last handed (`ItemRegistry.bootstrap(data, sort_weights)`), so a direct caller of the table needs no second argument. A catalog without the record hands in none, and an item that needs one then fails to build. The path without a catalog reads the shipped record through `CatalogRepository`.
- A body model that declares no size counts as medium (every shipped model declares one). A body whose kind no species row describes walks 1.0 and counts as medium.
- The `movement` and body-state citations in `registries/mechanisms.yaml` moved in run 1 (`held_pace`, `walking_clock.py::step_ticks`); run 2 still owns the mechanism rows' wording.

## Changes while building run 2
- `step_travel_ticks` mixes tiles and a shift's ticks, so it takes the ticks a tile costs as a number (`ticks_per_tile`, after the two positions); the caller still reads it from `own_pace`. The other pull functions take ticks only.
- `is_walking` is in `src/core/navigation_component.py` beside the fields it reads, so no new module. A body that never stepped is still, whatever its clock holds.
- The walking clock reads the catalog through `warmed_catalog()`.

## Changes while building run 3
- The order key is `claim_order_key(entity, tick)` and the clock value `step_start(entity, tick)`, both in `walking_clock.py`; the cap is `claim_wait_credit_max` in the walking settings.
- The step's stamina charge is `NavigationUpdate.step_stamina_paid` (a step and each side of a swap write it; two updates of a body add up). None means no step of its own: a pushed or lodging body gets no stamina and no extra waiting tick.
- A refused push aside also loses its step time and move stamps: it is a step that never happened.
- Unchanged on a refused step, because decision 9 does not name them: the free swing it drew, the way-round count of a way-round step, and a fulfilled swap contract.

## Scope guards
- No running, no stamina change, no graze, no carrying limit, no weight per item, no change to bows or readiness gain.
- No kind name in code. No second speed field.
- `src/engine/pipeline_phases/movement.py` is also touched by the memory clean-up branch: one line there (the routing order), no moves of code.
- `species.yaml` is also touched by the growth-pace branch (one field a row): add the field where `speed` stood.

## Acceptance criteria map
| Criterion | Where |
|---|---|
| a wolf, a troll and two people, one with 40 to carry, walk one road | scene in run 4: arrival tick of each on plain ground and on a road |
| a kind with no row fails at load | unit test of the schema |
| data, conditions included | decisions 2 to 4 |
| every kind of the daily worlds | all 14 rows filled |
| travel, hunger and finished work before and after | planner's measurement, one world, one day, before and after |

## Vision and consumers
- Next readers: running (4c) multiplies the same function by one factor; the pace guess of an unknown enemy reads the kind's `walk_ticks`; mounts, roads and weather each become one more factor in one place.
- Not tied to one use: nothing names a goal, a kind or a role.
- What it leaves open: weather slows only the gate, not the clock (today's state); it joins when weather is worked on.

## Risks
- Every ordinary journey takes about a quarter longer for people: later meals, fewer jobs a day. Disclosed on the owner's page, not tuned here.
- A pursuit between equals never closes, as today; a wolf now closes on a person.
- Doors: rule 8 gives waiting bodies the free tile first. It does not solve an occupied door.
- Cost: one weight sum per step taken, never per tick.

## Revert path
Revert the PR. A save made with it loads in the older code: the same fields.

## Design-fit review
architecture-reviewer, 2026-12-29: FIT_WITH_NOTES. "Kind, ground, load and wounds become one number in one function, with no new stored field, and no kind, goal or role is named in the code." Its six changes (module of `is_walking`, ticks converted once, when waiting counts, what a refusal takes back, worn items outside the bag, the saved `move_cost`) are taken in above. Disclosed: a small goblin in a guard's gear (11 of 35) walks about 3% slower.
