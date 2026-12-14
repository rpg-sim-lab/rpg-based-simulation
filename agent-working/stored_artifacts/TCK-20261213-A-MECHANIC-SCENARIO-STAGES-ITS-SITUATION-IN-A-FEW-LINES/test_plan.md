---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES
artifact_type: test_plan
phase: done
date: 2026-12-13
tags: [testing]
---

# test_plan for TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES

| AC | Test (in `tests/unit/tools/test_scenario_staging.py` unless said) |
|----|------|
| AC1 | each step: input state's canonical hash is unchanged, output differs |
| AC2 | added body vs a compiled body of the same population: kind, role, faction, occupation, class table member, hp/max_hp/atk/def/range, archetype, inventory, self model; earlier bodies identical to the plain compile |
| AC2 | moved body: position, region, home (homed kind), starting knowledge equals `starting_places` on the result; undeclared species raises |
| AC3 | every public step's docstring carries the before-tick-0 sentence |
| AC4 | `clock.py` module asserts; test that `NIGHT_WORLD_TIME == NIGHT_START_TICK` and `at_time` sets it |
| AC5 | N ticks give N trace entries; `until` stops at first match; `first_tick` None when never; no-arg calls unchanged |
| AC6 | two fields change differently; `delta` returns the named one |
| AC7, AC8 | `synthetic_examples/test_staging_examples.py` |
| AC9 | host GO, `-n 1`: the two new files, `synthetic_examples/`, the 86 files importing `tests.helpers.scenario`/`.clock`, mypy on touched files |

Also: `occurs_within` without a trace raises; `body_events` filters category and subject on a state with seeded events.

## Proof Plan
Test-only helpers; no `src/` change and no gameplay claim. Proof is the table above; CI runs the lanes on the PR.
