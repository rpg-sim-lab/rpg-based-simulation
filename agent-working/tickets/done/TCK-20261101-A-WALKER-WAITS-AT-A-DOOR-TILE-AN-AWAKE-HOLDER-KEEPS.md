---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS
phase: done
date: 2026-11-01
tags: []
---

# TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS

## Title
A walker waits at a door or service tile that an awake holder keeps

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Designer ruling 2026-11-01 (F3 Q4): awake door-tile holders are not just a side effect of sleepers. On the F3 arm (TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE; 15 runs, urban_political / frontier_living_world / crowded_frontier x s42-46, 5000t), served-bed door sleepers fell about 95%, but awake holders ROSE, base on 6fdfdf555 -> F3 arm (ticks / subjects):
- awake_walker_waiting 36209/164 -> 42999/209 (the designer predicted a fall);
- awake_idle_fatigue_project 57911/153 -> 63296/196;
- awake_other 11306/148 -> 19307/190 (urban 2798 -> 11972; F3's diagnostic (a) classifies it first);
- awake_idle_hunger_project 2951/126 -> 3901/160.
COUNTS FIRST. No fix shape before the designer reads the counts.

## Scope
Replaced by rpg-designer on 2026-12-29, after the count in TCK-20261103 showed that a crowd at the inn's door stops exhausted people from eating. First one read-only count, then the rule its largest class asks for.

**The count.** Pinned runs, 7200 ticks: urban_political seeds 44 and 45, frontier_living_world seed 44. For each tick a body that is awake between two collapses, with food as its goal, is within 3 tiles of an inn:
1. each of the inn's four door tiles: can it be stood on at all, is it free;
2. each body on a door tile: kind, hostile to the walker or not, hunger, sleep debt, goal, act and last outcome, has a walk target or not;
3. for the same body: ticks since it came to the tile, ticks since a service last succeeded for it there;
4. the walker: whether another door tile was free, each failed step with its cause.
Summed as ticks and spells per class of holder.

**The rule, by the largest class of blocked ticks:**
- collapsed or asleep: a door tile is no place to lie; the designer rules the shape ("falls where it stands" is the owner's rule);
- awake with nothing to do, or already served: it steps off by its own decision to the nearest allowed tile, with the resting rule's tile search, no second list;
- awake, wants the meal, in reach, not served: a defect of the service; repair that;
- served again and again, or working a shift: turns, the real queue (TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE);
- awake, wants to leave but shut in: the two change places;
- none, a door tile was free: a walking defect; aim at the free tile.
If two classes matter, the larger comes first as its own change.

## Out of Scope
A real queue as the first step, serving from more tiles, pushing the holder aside. Bed reservation. The non-person door sleepers on frontier (F3 diagnostic (b)). Precedence-family sites (TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED and siblings).

### Who holds the door (count for AC1, q1069, 2026-12-29, throwaway ca0bd3bb8a)
Counted: every tick in which a body whose goal is food stands near an inn; the holders of the inn's four door tiles in that tick, by class. Code: main before the walking clock.

| holder of a door tile while none is free | town world, seed 44 | town world, seed 45 |
|---|---|---|
| awake, nothing to do there | 18,115 (71%) | 15,054 (76%) |
| collapsed | 4,077 (16%) | 2,495 (13%) |
| served in the last 20 ticks | 2,974 (12%) | 1,967 (10%) |
| wants the meal, in reach, not served | 452 (2%) | 313 (2%) |
| wants to leave | 38 | 27 |
| **ticks of a walker near the inn with all four tiles held** | 6,414 of 6,525 (98%) | 4,964 of 5,336 (93%) |

Most of the idle holders have no goal at all and have stood there for more than 200 ticks. The mixed frontier (seed 44) has no such crowd: 23 walker ticks, 2 with all tiles held.

### The rule (rpg-designer, 2026-12-29, AC2)
"A body whose present aim does not need this door does not stay on its door tiles. With nothing to do, it steps aside to the nearest allowed tile." It holds for every place with a door and every kind; nobody reads who waits.
1. The test is the aim. Using the service, working a shift there and walking through are allowed; once served, the aim is gone.
2. The tile comes from the search the resting rule has (free, walkable, no draining ground, at least 2 from every service door). With no allowed tile in reach the body stays, and that is counted.
3. Stepping aside is what a body does when its decision is to idle, not a reflex between two decisions. An aim that does not need the door (company, rest) does not end on a door tile when another tile serves it as well. The rule never blocks an aim.
4. AC3 gets a second scene: four idle holders ringed in by waiting hungry bodies, with no free tile beside the holders. If they are stuck, the scene goes to the designer, and changing places becomes part of this ticket.
5. Collapsed holders stay where they fall; decided after the recount of AC4.

The plan goes to the designer before the build. Order: after the walking clock.

## Acceptance Criteria
- AC1: the table of blocked ticks and spells per class of holder stands here, with worlds, seeds and the commit.
- AC2: the designer's choice of the rule stands here before the plan.
- AC3: one real-kernel scene: an inn whose door tiles are all held by that class, a starving person and an animal the inn serves two tiles away; both eat within a bounded time. With the rule off, neither eats. A second scene: four idle holders ringed in by waiting hungry bodies; they get out and everyone eats within a bounded time.
- AC4: the collapses are counted again after the change. If the loop remains, the question about the collapse goes to the owner with numbers.

## Related Tickets
TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE (F3); the N14 nav/sleep ticket (2.153 / 2.154); TCK-20261021-A-CROWDED-SERVICE-DOOR-BLOCKS-A-STARVING-SUBJECT; TCK-20261031-AN-ENGAGEMENT-OVERRIDES-A-PRESSING-NEED.

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md 2.153, 2.155; registries/mechanisms.yaml town_services.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS/

## Related Code Areas
src/engine (navigation, occupancy), src/ai/goals (fatigue scorer), town services admission.

## Assumptions / Open Questions
Order: after F3 closes and N14 is re-measured on F3 (owner order #715 6543553366). Dispatch needs an owner go.

## Implementation Notes
**The rule (plan steps 1 to 3).** `rest_tile.py` answers two questions, `on_a_door` and `tile_off_the_doors`, from the resting rule's tile search, with no one-tile fallback. `step_aside_update` in `tactical_objective.py` is asked where the tactical pass decides to idle; a guard standing on its post is not asked. The trace records `ReflexId.STEP_ASIDE` with the fact `tile_found`. The idle branch is the module helper `_idle` in `tactical.py`. An act is an `ENTITY_ACT` task with a payload that the decision does not end; a leftover `ENTITY_MOVE` task is a walk.

**Unit worlds.** The guard of the unit stands on the inn's north door. The hero of `test_with_no_way_out_an_idle_hostile_beside_it_is_neither_fought_nor_fled` stands on no door tile; its claim is unchanged.

**Scenes (plan steps 4 and 5).**
- The inn's own tile is walled in the crowd, ring and served scenes. On an open tile a body walks onto the inn and is served there, not from a door.
- The worker of the "who stays" scene works at a building that pays for shifts; without pay the shift does not hold.
- Ring bound: 166 ticks, twice the slowest first meal (tick index 83). In a longer run the holders in the control arm find aims of their own.
- Served scene: 240 ticks, 200 after the meals. Later a served body is hungry again and returns, which is a new aim.
- "Nobody was pushed" is read as: no body moves more than one tile in a tick.
- The old-code arm: `test_four_idle_holders_leave_the_doors_and_two_starving_bodies_eat` must fail without the rule, because the four holders keep the doors and neither waiter eats.

**Documents (plan step 6).** Chapter 4 and divergence 2.346, with a pointer in 2.319. The parity ledger is left to the milestone update. The tests behind each sentence of the law text ("unit" is `test_idle_body_steps_off_the_door.py`, "tile" is `test_rest_tile.py`, "scene" is `test_an_idle_body_leaves_the_door.py`):

| Law sentence | Test |
|---|---|
| every kind walks off; off a door it stays; no waiter is needed | unit `test_with_no_aim_on_a_door_it_walks_to_the_allowed_tile`, `test_with_no_aim_off_the_door_it_stays` |
| any building | tile `test_a_door_tile_is_one_step_from_a_building_of_any_kind`; scene `test_idle_holders_leave_the_doors_of_a_guild_too` |
| the resting search, the full clearance, no one-step fallback | tile `test_from_a_door_it_steps_to_the_nearest_tile_two_from_every_door`, `test_with_only_tiles_one_step_from_a_door_there_is_none`; unit `test_the_trace_says_whether_there_was_a_tile` (no tile: empty update) |
| sleeper (also the collapsed), lodger, act | unit `test_a_sleeper_and_a_lodger_start_no_walk`, `test_a_body_that_holds_an_act_starts_no_walk` |
| own step, own walk, guard on post | unit `test_a_hungry_body_with_a_live_project_takes_its_own_step`, `test_the_stored_walk_of_a_live_project_is_left_alone`, `test_a_guard_on_its_post_on_a_door_stays` |
| a finished meal | unit `test_after_a_finished_meal_it_gets_the_idle_task_and_the_walk_together` |

The company limit has no test: no goal names a place for company today.

## Test Summary
- q1223, q1231, q1232, q1243: scenes and units while building; the two older scenes that assumed a body with no goal never leaves a door were changed (named in the pull request).
- q1272 (254b5a09b4, main merged): 5,154 passed, 3 skipped, mypy 0.
- Each scene runs with the rule off as control.

Three game days, old code against new code, same seeds (q1234, q1235, q1270, q1271; 7,200 ticks each):

| world, seed | collapses | meals | deaths | door tiles empty, of 1,152 looks |
|---|---|---|---|---|
| urban_political 44 | 596 > 10 | 125 > 176 | 4 > 6, all in fights | 687 > 866 |
| urban_political 45 | 89 > 20 | 161 > 159 | 5 > 4 | 615 > 833 |
| frontier_living_world 44 | 63 > 27 | 271 > 253 | 43 > 36, all in fights or on harmful ground | 944 > 1,015 |

- Small plant eaters in the frontier: 73 > 44 meals, because they lived 11.6 > 7.6 days in all; per day lived 6.3 > 5.8. No body starved in either arm.
- Four bodies in urban_political 45 still try to step off a door 46 to 96 times each. One was traced: its four neighbours stand still and shut it in. rpg-designer (2026-12-30): the rule ships, the crowd goes to TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE.

## Files Changed
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/observability/goal_choice_trace_contract.md
- registries/mechanisms.yaml
- src/core/reflex_id.py
- src/engine/rest_tile.py
- src/engine/tactical.py
- src/engine/tactical_objective.py
- tests/mechanic_scenarios/test_a_body_with_goods_and_no_goal_stays_where_it_is.py
- tests/mechanic_scenarios/test_a_body_with_no_bed_sleeps_away_from_the_inns_door.py
- tests/mechanic_scenarios/test_an_idle_body_leaves_the_door.py
- tests/unit/engine/test_idle_body_steps_off_the_door.py
- tests/unit/engine/test_rest_tile.py

## Completion Summary
A body with nothing to do no longer stays on a door tile: it walks to the nearest free tile two away from the doors it knows. Sleepers, lodgers, bodies that are busy, guards on their post and bodies that weigh a danger stay. Collapses at the crowded inns nearly end. A door inside a standing crowd stays a case of its own (the queue ticket).
