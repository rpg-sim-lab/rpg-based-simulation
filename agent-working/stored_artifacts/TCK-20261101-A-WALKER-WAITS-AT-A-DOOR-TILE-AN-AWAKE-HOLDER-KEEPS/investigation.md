---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS
artifact_type: investigation
date: 2026-12-30
tags: []
---

# Investigation

Read at 08d69d23bc (contains main with the walking clock, PR #1498). Source reading only; nothing was run. The raw data of the count (q1069) is not in the repo, so its largest class, "awake, nothing to do there", cannot be split further here.

## Why an idle body stays on the door
- A decision with nothing to do ends in the last line of the carry-on part of `TacticalDecisionSystem.evaluate_entity_intent` (`src/engine/tactical.py:355`): `return _leave(entity, EntityUpdate(entity_id=entity.id), state.tick)`. It changes nothing, so the body stands where its last aim left it.
- It is reached after the leash, `rest_in_place_update`, `pursue_objective`, guard duty and regrouping gave nothing.
- An idle body decides every 10 ticks, staggered by its id. A sleeper, an awake rest, a shift and a gathering hold their task and are not asked, apart from wakes.
- **No idle or wander movement exists.** `wander_destination` (called at `tactical.py:389`) breaks a stalemate in a fight. `lodging.leave_tile` serves a lodger that gets out of bed, and it takes the first free tile, a door included.
- ch04 states today's behaviour (`docs/mechanics/04_strategic_cognition.md:25`): "A body that carries goods and has no goal stays where it is until a goal sends it".

## What the resting rule offers (`src/engine/rest_tile.py`, divergence 2.319)
- Door tile = orthogonal neighbour of a building tile. `_true_buildings_near` and `_clear_of(tile, buildings, clearance)` (35-43) answer "how far from a door".
- `_Elsewhere` (66-92) tests a tile to walk to: distance from remembered buildings, no perceived body on it, standable, inside the home range, not given up, harmless land. `nearest` searches by distance, then row, then column.
- Numbers in data: `data/content/strategy/activity_settings.yaml`, `sleep.door_clearance_tiles` 2, `sleep.rest_search_tiles`.
- `rest_tile_for` (123-144) asks clearance 2, then falls back to 1. It also keeps the tile already walked to, by the project's objective.
- `_Elsewhere` takes a project kind only to ask whether the tile was given up for that walk. The kind "none" works.

## How a walk without a project behaves
- `tactical_objective._walk_to` (64-66) stores a target and issues no task. The body stays idle, walks one tile at a time, and goes on deciding.
- `purpose_of` gives the project kind "none" when no project is current. `walk_ownership.clear_orphaned_walks` leaves such a walk alone (`navigation_purpose.py:92-97`).
- `building_arrival._end_project` (32-37) sets the current project to "", so a body that was just served files its walk under "none".
- Two source tests check every writer of a target: `test_propose_target_single_path.py` (the value must come from `propose_target`) and `test_target_purpose_static.py` (the purpose must be a name bound from `purpose_of`). Both already know `_walk_to` as a builder. Neither accepts `objective_walk_purpose` as a binder.
- When a new goal has a place, the strategic pass replaces the target.

## Once served
`building_arrival._hunger_arrival` ends the hunger project when hunger is below 20 (`HUNGER_NEED_FLOOR`) or nothing can be done there. The next idle decision is then the first one without an aim.

## Changing places exists already, for a mutual wish
`MovementPhase.resolve_position_swaps` (`src/engine/pipeline_phases/movement.py:96`) exchanges two adjacent bodies when each one's next step is the other's tile and neither is mid-step or holding. Nobody is pushed: a push (`MovementSystem._yield_update`) needs a strictly higher priority, and only a body below 30% health has one (`legality.py:492`).

So a ringed-in holder that wants out and a waiter that wants its tile can already swap, once the holder has a target. Three things can prevent it:
1. The holder's first step points at a waiter that is not heading for the holder's own tile.
2. After about 6 blocked ticks the walk is cleared (`movement.py:417`, `wait_count >= 5`). `wait_count` falls only on a successful step, so from then on a renewed target may last only the tick it is written. Two blocked bodies that decide on different ticks may then never want each other's tile at the same time.
3. A waiter that gives up the inn for a while has no wish to swap.
Reading cannot settle this. The ring scene must.

## Bodies that must not be moved
| Body | Why it is safe today | What the plan must keep |
|---|---|---|
| asleep, collapsed, lodged | holds its task; the brain is asked only on a wake | an explicit guard |
| on a shift, gathering, resting awake, eating | same | an explicit guard |
| arrived at an aim that gives an empty step | `pursue_objective` returns an update, so the last line is not reached | nothing |
| guard on its post beside an interacting leader | `guard_pos == position` falls through to the last line (`tactical.py:319-337`) | a guard, or it circles between post and side tile |
| under a felt danger with nothing to win | returns at `tactical.py:303` before the carry-on part | nothing |

## Facts that differ from the ticket
1. "An animal the inn serves": an inn admits only bodies with the trait `keeps_coin_and_trades` (`data/content/living/species.yaml`: human, goblin, orc, elf, dwarf, lizardfolk) and a prepared-food diet. No animal is served. The second kind in the scene has to be one of these.
2. "Changing places" exists for a mutual wish. Only a one-sided exchange would be new.
3. The resting rule counts the neighbour tiles of every building, not only of those with a service. It also has a one-tile fallback, which the designer's rule does not.
4. The change does not sit in the ticket's code areas (navigation, fatigue scorer, admission) but in `rest_tile.py`, `tactical_objective.py` and the last line of the tactical pass.
5. "Company" as an aim: `SocialScorer` names no place, so it starts no walk. No company aim ends on a door today by its own walk.

## Tests that may move
- Idle bodies beside a building: `tests/mechanic_scenarios/test_a_body_with_no_bed_sleeps_away_from_the_inns_door.py`, `test_a_hungry_body_with_coin_looks_for_an_inn.py`, `test_a_tired_body_walks_only_to_a_bed_it_knows_of.py`, `test_an_exhausted_hungry_body_eats_between_its_shifts.py`, `test_a_finished_goal_is_followed_in_the_kernel.py`, the guild and gear scenes, `tests/integration/scenarios/test_a_broke_hungry_worker_earns_and_then_eats.py`, users of `tests/unit/engine/lodging_kernel.py`.
- `test_a_body_with_goods_and_no_goal_stays_where_it_is.py` guards the ch04 sentence. Its body is not on a door, so it should hold.
- Pinned hashes of town worlds.

## Overlap
- TCK-20261228-RUNNING-COSTS-BREATH: `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md`, `registries/mechanisms.yaml`, and possibly `src/engine/tactical.py` (its chase and flight branches; here only the last line and guard duty). It gives every ordinary walk `haste` 0, so stepping aside walks. Not shared: `rest_tile.py`, `reflex_id.py`. This plan leaves `movement.py` and `walking_clock.py` alone.
- TCK-20261223 (bodies round a guild door): the same rule; recheck it after this one.
- TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE: separate, order among those who still want the service.
- TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME: a longer meal is a held act, which the guard covers.
