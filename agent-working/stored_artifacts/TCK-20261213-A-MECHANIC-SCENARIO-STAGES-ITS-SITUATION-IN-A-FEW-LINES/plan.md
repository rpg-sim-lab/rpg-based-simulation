---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES
artifact_type: plan
phase: done
date: 2026-12-13
tags: [testing]
---

# plan for TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES

## Files (5)
1. `tests/helpers/clock.py`: `NIGHT_WORLD_TIME = NIGHT_START_TICK` (first night tick), asserts `is_night(N)`, `not is_night(N - 1)`, and next day.
2. `tests/helpers/staging.py` (new). A **selector** reads a state and returns an id or record; a **step** is `Stage` (state -> new state).
   Every docstring says "setup state before tick 0 only".
   - selectors: `pick_body(state, species=None, role=None) -> int` (lowest matching id, `LookupError` if none).
   - steps: `add_body(world_id, kind, at, seed=42)`; `with_needs(body_id, **needs)` (field names of `biological`, unknown name raises);
     `at(body_id, pos)`; `at_time(world_time)`; `place_food(kind, near, charges, world_id=None)`; `remove_nodes(kind)`; `stage(*steps)`.
   - `place_food` clones a compiled `ResourceNodeState` of that kind (from the state, else from a compile of `world_id`), with a new
     id, on the nearest free tile to `near`; `ValueError` if neither has one.
3. `tests/helpers/scenario.py`: `run_scenario(..., trace=None, until=None)`; `ScenarioRun` gains `initial_state`, `trace` (tuple),
   `first_tick`; `run_with_control` passes `trace`/`until` through. `ticks` = ticks actually run. Readers `body_events(state,
   body_id, category)`, `occurs_within(run, pred, ticks)` (raises if the run has no trace), `delta(run, read)` = `read(final) -
   read(initial staged state)`.
4. `tests/mechanic_scenarios/synthetic_examples/test_staging_examples.py`: synthetic label, lane `perf-cert-arena`, helper claims
   only, one ~15-line body + needs + time + food + run + occurrence + effect example with a control arm.
5. `tests/unit/tools/test_scenario_staging.py`, beside `test_replay_diff.py`.

## Where this differs from the ticket's wording
- `add_body` needs `world_id`: a state does not carry the world it came from. New body id = `state.next_entity_id` before the step.
- Steps take a body **id** (`with_needs(orc, ...)`), so they stay `state -> state`.
- One `place_food` for node kinds; no separate `place_items` (ground items are not covered).
- `add_body` covers only species the world declares (investigation).

## Order
Write code and tests; `ast.parse` and static read only; ask rpg-planner for the host slot; run AC9 scope; close; push; PR.

## Not changed
`src/`, `src/testing/scenario_runner.py`, existing scenarios, workflows.
