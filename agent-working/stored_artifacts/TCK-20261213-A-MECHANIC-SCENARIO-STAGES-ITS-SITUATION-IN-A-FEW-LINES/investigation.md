---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES
artifact_type: investigation
phase: done
date: 2026-12-13
tags: [testing]
---

# investigation for TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES

## Build path for add_body (rpg-planner condition a)

Gate worlds are built by `WorldRepository("data/worlds").load_world_with_context(world)` then
`WorldCompiler.compile(spec, seed, context=context)` (`tools/test_architecture/rpg_gate_run.py:60-61`; named in
`rpg_gate_harness.py:76`). `tests/helpers/scenario.py::compile_world` makes the same two calls.

There is no one-body function: entities are built inside the loop of `WorldCompiler.compile` (`src/worldbuilding/compiler.py`,
step 6). A new one would be a `src/` change (out of scope); copying the builder chain would be a hand-built body (ruled out).

What works without either: recompile the same world with **one extra `PopulationSpec` appended at the end** of `spec.entities`
(a `count=1` copy of a declared population of the wanted species, `spawn_region` = the region holding `at`), and take the
highest-id body from the result.
- Appended last, so every earlier body keeps its id and draws (draws are keyed by entity id and seed).
- The copy keeps the population `id`, so `context.entities[pop_key]` resolves the same profile (hp, atk, species,
  archetype, faction, declared inventory). `model_copy` does not re-run spec validation; `compile` takes the object.
- Limit: only a species the world already declares can be added. Any other raises `ValueError` naming the declared ones.

After the compile the body is moved: `navigation.position` = `at`; `home_position` = `at` for homed kinds; `region_id` = the
region of `at`. Its id becomes the staged state's `next_entity_id` (`AuthoritativeState.__post_init__` advances it).

Starting knowledge: the compiler gives it from the drawn tile (`known_places.with_starting_knowledge`; homed kinds use food
within a radius of home). After the move it is forgotten and recomputed with the same function on the staged state, so the body
knows what one born at `at` would. Nodes placed by a later step are unknown to it, as for compiled bodies.

## Other findings
- `recent_world_events` is a rolling window of 500 (`src/engine/apply.py:397`), not one tick: `body_events` returns what the
  window holds and its docstring says so; per-tick counting must compare `event.tick`.
- Entity event subjects are `str(id)`; node events use `str(node_id)`, so `body_events` is by category and subject together.
- `ScenarioRun(...)` is constructed only in `scenario.py`, so added fields with defaults break no caller.
- 86 test files import `tests.helpers.scenario` or `.clock` (AC9 scope), several of them integration tests.
- Night is `[1800, 600)`. `NIGHT_WORLD_TIME = NIGHT_START_TICK` mirrors `DAWN_WORLD_TIME = NIGHT_END_TICK`.
