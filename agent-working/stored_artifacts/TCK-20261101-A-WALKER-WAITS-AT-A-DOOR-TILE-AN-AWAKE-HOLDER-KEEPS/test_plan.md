---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS
artifact_type: test_plan
date: 2026-12-30
tags: []
---

# Test Plan

## Units, step 1 (`tests/unit/engine/test_rest_tile.py`)
1. `on_a_door`: true on each of the four neighbours of a building, false on a diagonal tile and 2 tiles away; the same for two different building kinds.
2. `tile_off_the_doors` from a door: the expected tile, at least 2 from every door.
3. Two buildings side by side: the tile is clear of the doors of both.
4. A body stands on the nearest tile, or its land drains health: the next allowed tile.
5. Only tiles one step from a door are free: None (where `rest_tile_for` still returns one).
6. The stored walk's tile is kept while allowed, and replaced when a body stands on it.

## Units, steps 2 and 3 (`tests/unit/engine/test_idle_body_steps_off_the_door.py`)
Through `evaluate_entity_intent`, parametrised over human, goblin and wolf where it says "kinds".
7. Kinds: no aim, on a door: a walk to the allowed tile, purpose kind "none", gated, no `ENTITY_MOVE` task.
8. Kinds: no aim, off the door: the update is empty, as today.
9. Asleep; lodged: no walk.
10. Holding a shift, a gathering or an awake rest: no walk.
11. Holding a finished meal with no project: idle task and walk in one update.
12. A live hunger project at the door: its own step, no stepping aside.
13. A live project's stored walk stays untouched.
14. A guard on its post on a door stays; the same body without the interacting leader steps aside.
15. No allowed tile: empty update and a `STEP_ASIDE` record with `tile_found` false; with a tile, true.
16. Trace on and off give the same update.
17. The state before and after the decision is equal (the decision only reads).

Must pass unchanged: `test_propose_target_single_path.py`, `test_target_purpose_static.py`, `test_reflex_trace_sites.py`, `tests/unit/observability/test_reflex_trace.py`, `test_walk_ownership.py`, `test_a_body_with_goods_and_no_goal_stays_where_it_is.py`.

## Scenes (`tests/mechanic_scenarios/test_an_idle_body_leaves_the_door.py`)
Real kernel through `run_with_control`. World as in `test_a_body_with_no_bed_sleeps_away_from_the_inns_door.py`: inn at (10,10), door tiles `REACH`, everyone rested. Control: the same world with the rule off (`step_aside_update` replaced by one that answers None). Each arm asserts its setup before the first tick: holders on all four doors, no project, hunger 0. Each scene prints and asserts its final result.

| Scene | Start | Rule on | Control |
|---|---|---|---|
| A crowd | four idle holders (human, goblin, wolf, human); a starving human and a starving goblin with coin, both told of the inn, two tiles away | both have eaten: hunger lower, coin spent, alive. All holders end off the doors and alive | neither has eaten; the holders still stand on the doors |
| B ring | the four holders of A; on the eight tiles at distance 2 from the inn, hungry humans and goblins with coin | every waiter has eaten, every holder is out and alive, nobody was pushed | no waiter has eaten |
| C who stays | on the four doors: a sleeper, a body on a shift, a body with nothing to do, a wolf with nothing to do | the first two keep their tile while the act lasts; the other two leave | all four stay |
| D no circling | one served human and one served goblin on doors, 200 more ticks | each steps aside once; its tile is the same over the last 50 ticks; no return without a new goal | both stay on their door |

Bounds: A 200 ticks, B 400 ticks. Print the tick of each meal. If all have eaten in half the bound, lower it to twice the slowest meal; never raise a bound to pass without the planner. The control must stay valid for the whole bound: if a holder finds a goal of its own, remove what gives the goal (a known place, a need), not the assertion.

Scene A also runs with a guild hall in place of the inn, holders only: they leave its doors too.

## Runs on the host (slot needed)
1. After run 1: `tests/unit/engine`, `tactical`, `movement`, `strategic`, `observability`, `tests/unit/tools/test_mechanism_registry_completeness_check.py`, `tests/architecture`, type check, code health.
2. After run 2: the new scenes and the files under "Tests that may move" in `investigation.md`, slow ones included, old and new code.
3. Before the PR: whole `tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools`, `tests/simulation_quality`. Collected equals run. Pins move only with a reason.
4. The recount (step 7), as its own measurement run.

## For the PR body
- Watch: bodies stand 2 to 3 tiles from inn, guild and shop doors, and the doors are free. Wrong if: bodies walk to and fro beside a door, or a guard, sleeper or shift worker leaves its place.
- SimQ coverage: `STEP_ASIDE` is seen only with the reflex trace on; no scorer reads it. Meals and collapses are what a scorer can see.
