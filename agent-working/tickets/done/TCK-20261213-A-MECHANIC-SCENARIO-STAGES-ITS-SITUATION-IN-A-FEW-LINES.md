---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES
phase: done
date: 2026-12-13
tags: [testing]
---

# TCK-20261213-A-MECHANIC-SCENARIO-STAGES-ITS-SITUATION-IN-A-FEW-LINES

## Title
A mechanic scenario stages its situation (body, needs, time of day, nearby food) and asserts occurrence and effect in a few lines

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Owner decision 2026-12-13 22:30 (#1093 comment 7675667944, item 1, relayed by lead-planner-u24): a behaviour claim gets a
mechanic outcome scenario before any long measurement stage. Writing one today costs about 80 lines because each of the 38
compiled-world scenarios in tests/mechanic_scenarios hand-rolls its own staging (pick a body, set hunger, move it, edit nodes,
set world_time), its own trace dataclass and its own kernel loop. This ticket adds test-only helpers on top of
tests/helpers/scenario.py so "a starving orc at night with food nearby, N ticks, it eats" is a few lines. Scope agreed with
rpg-planner (owner of tests/helpers and tests/mechanic_scenarios), who grants this ticket the write scope below.

## Scope
1. Staging steps in tests/helpers (scenario.py or a new module next to it): pure `AuthoritativeState -> AuthoritativeState`
   functions that compose, applied only to the setup state before tick 0:
   - `pick_body(state, species=..., role=...)`: select an existing body from a compiled world.
   - `add_body(kind, at=...)`: add a new body through the same spawn/compile path the gate worlds use (the classic compiler),
     never a hand-built EntityState.
   - `with_needs(body, hunger=..., fatigue=..., ...)`, `at(body, pos)`.
   - `at_time(NIGHT | DAWN | DAY)`, with `NIGHT_WORLD_TIME` added to tests/helpers/clock.py, derived from the calendar data and
     `is_night` like DAWN/DAY (module-level asserts as for the others).
   - `place_food` / `place_items(near=pos, kind=..., charges=...)` and `remove_nodes(kind)`.
   - `stage(*steps)` to chain them into one Stage usable by `run_scenario(stage=...)` and `run_with_control`.
2. Tracing: `run_scenario` gains an optional per-tick `trace=` observer and an optional `until=` predicate (stop at the first
   tick where it holds). `ScenarioRun` gains `.trace` (one entry per tick run) and `.first_tick` (None when never matched).
   Existing callers are unchanged (both default to None).
3. Readers and assertions: `body_events(state, body_id, category)` over WorldEventCategory; `occurs_within(run, pred, ticks)`
   for occurrence; `delta(run, read)` for effect (value at the last traced tick minus value at the start).
4. Synthetic examples in tests/mechanic_scenarios/synthetic_examples/, labelled synthetic like the existing file, showing
   stage -> run -> observe with a control arm.
5. Unit tests for the helpers themselves (tests/helpers is rpg's; place them beside the existing helper tests or under
   tests/unit, whichever the existing helper tests use).

## Out of Scope
- src/testing/scenario_runner.py: untouched (old one-actor route scorecard runner, not kernel-based).
- Rewriting or migrating any existing scenario (a later rpg-planner ticket).
- Any gameplay claim, including the starving-orc-at-night and rested-sleep scenarios (rpg-planner's scenario-first ticket,
  the first user of these helpers).
- The in-run loop detector (rpg-planner, src/observability monitor check).
- Any src/ change.

## Acceptance Criteria
- [x] AC1: Each staging step is a pure function returning a new state; a test shows the input state is unchanged.
- [x] AC2: `add_body` builds through the compile/spawn path the gate worlds use; its docstring says so, and a test shows the added
  body matches a compiled body of the same kind on the derived fields that path sets.
- [x] AC3: Docstrings of all staging steps state they touch only the setup state before tick 0.
- [x] AC4: `NIGHT_WORLD_TIME` has no new literal hour: it derives from calendar constants and `is_night`, with module-level asserts.
- [x] AC5: `trace=` gives exactly N entries for N ticks; `until=` stops at the first matching tick and `.first_tick` reports it;
  `.first_tick` is None when no tick matches. Existing callers of `run_scenario` / `run_with_control` pass unchanged.
- [x] AC6: `delta` reads the named field (a test where two fields change differently).
- [x] AC7: Synthetic examples assert only about the helpers (trace length, until stop, delta field), never gameplay; they carry the
  synthetic label and declared lane like test_scenario_helper_examples.py.
- [x] AC8: A worked example reaches "body + needs + time + nearby food + run + occurrence + effect" in at most about 15 lines of
  test body (shown in a synthetic example; no claim about what the body does).
- [x] AC9: Tests run only under rpg-planner's HOST GO (host held by a measurement until about 08:00 12-14); writing code before then
  is fine. Scoped run: the new helper tests, tests/mechanic_scenarios/synthetic_examples, every test importing
  tests.helpers.scenario or tests.helpers.clock, plus mypy on touched files.

## Related Tickets
- rpg-planner's scenario-first ticket (starving orc at night eats; rested sleep ends the fatigue project), branch
  rpg-planner-tickets-12: first user of these helpers.
- rpg-planner's in-run loop detector ticket (owner item 2): no overlap.

## Related Docs
- docs/testing/test_taxonomy.md §5 (test levels; mechanic_scenario level)
- docs/plans/test_architecture/reference/milestone_design_notes.md (R2 scenario lane selection)

## Related Stored Artifacts
- none

## Related Code Areas
- tests/helpers/scenario.py, tests/helpers/clock.py, tests/helpers/entities.py
- tests/mechanic_scenarios/synthetic_examples/test_scenario_helper_examples.py
- tests/mechanic_scenarios/test_forage_loop_wild_food.py (the hand-rolled pattern these helpers replace later)
- src/worldbuilding/compiler.py (add_body's build path), src/core/calendar.py (is_night)

## Assumptions / Open Questions
- Which builder call the gate worlds use for a single added body is to be confirmed in investigation (name the build path
  before writing add_body); if the compile path cannot add one body cleanly, stop and ask testing-planner, who asks rpg-planner.

## Durable state, lifecycle and clocks
Test-only helpers; no durable simulation state. Staging edits only the setup state before tick 0; the run goes through the real
Kernel.

## Problem
A mechanic scenario costs about 80 lines of hand-rolled staging and tracing, so behaviour claims go straight to long measurement
stages instead.

## Approach
Composable pure staging steps plus trace/until on run_scenario, and occurrence/effect readers, on top of tests/helpers/scenario.py.

## Revert Path
Revert the PR; the helpers are additive and existing callers are unchanged.

## Implementation Notes
- Plan approved by testing-planner with four changes; rpg-planner accepted the add_body approach under condition (a) with four
  additions (both relayed by testing-planner, 2026-12-13). All eight are in the code and tests.
- add_body compiles the world again with a one-body copy of a declared population appended last (the gate's two calls), moves that
  body into the incoming state under the incoming `next_entity_id`, and recomputes its starting knowledge.
- Accepted differences from the Scope wording: `add_body` takes `world_id`; steps take a body id; one `place_food` for node kinds
  (no `place_items`, ground items are not covered); only species the world declares can be added.
- Docs search: the world-rules scenario notes that name `tests/helpers/scenario.py` and the engine contracts' `run_scenario`
  (certification harness, another function) stay true; no edit.
- Added beyond the plan: `remove_nodes` also removes each body's memory of the removed nodes (through `known_places.forget`).

## Test Summary
Final, at `7ca2b9c05` under rpg-planner's HOST GO (run r3, rc 0): 24 passed (`tests/unit/tools/test_scenario_staging.py` and
`tests/mechanic_scenarios/synthetic_examples`); mypy on the 5 touched files: no issues.
- The mypy run uses the project config with the 5 files and `--follow-imports=silent`: the repo's mypy target covers `src/` only,
  so it checks none of them.
- The full AC9 set (89 test files) ran once, at `5b35f5eb8` (r1): 937 passed, 4 xfailed, 2 failed, both mistakes in the new test
  file. Since then: typing fixes, `run_with_control` rewritten to explicit arguments (its only users are in the r3 set), and test
  lines. CI runs the lanes on the PR.
- `main`'s `tests/helpers/scenario.py` has 8 mypy errors under the same command; this change removes them.
- The three perf inventory `--check` runs pass (line numbers ignored).

## Files Changed
- `tests/helpers/staging.py` (new): staging steps and selectors.
- `tests/helpers/scenario.py`: `trace=`, `until=`, `ScenarioRun.initial_state/trace/first_tick`, `body_events`, `occurs_within`, `delta`.
- `tests/helpers/clock.py`: `NIGHT_WORLD_TIME`.
- `tests/mechanic_scenarios/synthetic_examples/test_staging_examples.py` (new).
- `tests/unit/tools/test_scenario_staging.py` (new).
- `docs/testing/test_taxonomy.md`: the mechanic-scenario row names `staging.py`.

## Completion Summary
A mechanic scenario can now be staged and read in a few lines: pick or add a body, set needs, place and time, add or remove food,
run with a per-tick trace or a stop condition, and read occurrence and effect. No `src/` change and no existing scenario changed.
Limits: `add_body` covers only species the world declares; ground items are not staged.
