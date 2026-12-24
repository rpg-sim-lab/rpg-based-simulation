---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST
phase: done
date: 2026-12-13
tags: [testing]
---

# TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST

## Title
Each behaviour claim in a measurement plan gets a mechanic outcome scenario first; long multi-seed stages stay for whole-world outcomes

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Owner go 2026-12-13 22:30, logged on #1093, relayed by the lead (item 1 of 3: scenario first). It follows a comparison with how RimWorld, Dwarf Fortress, Factorio and Paradox test.
A behaviour claim ("a starving orc at night with food nearby eats") is proven by a small scenario through the real kernel in a few seconds. Today such claims wait for a long multi-seed stage. Long stages stay only for whole-world outcomes: wipeouts, death rates, slow failures.

## Scope
1. The rule, written where RPG measurement plans are written: `tools/rpg_measure/README.md` (rpg-owned). Each behaviour claim in a plan names its mechanic scenario test id, or names the gap and the ticket that fills it. A stage is planned only for a whole-world outcome.
2. The first scenario, as the worked example: a starving orc at night with food nearby eats within N ticks. It lives in `tests/mechanic_scenarios/` and runs through the real kernel, like `tests/mechanic_scenarios/test_hungry_wolf_meets_a_wounded_person.py`. It uses `tests/helpers/scenario.py` (`compile_world`, `run_scenario`) and `tests/helpers/entities.py` (`with_biological` and friends).
3. A gap list: each "spawn this situation" step that takes more than a few lines today (set the hour to night, place one food item or node next to a body, set one body's hunger). Each gap is handed to testing-planner as a helper request; this ticket does not write the helpers.
4. A pointer line in `docs/testing/test_taxonomy.md` §5 (Test Levels) only if its owner agrees (see below).

## Out of Scope
- Running stages on GitHub.
- Replay or hash regression.
- Writing the shared scenario helpers. They belong to testing-planner (`tests/architecture/**`, `docs/plans/test_architecture/**` route there).
- Changing `src/testing/scenario_runner.py` (the YAML scorecard runner). The scenario uses the kernel helpers above.
- Converting old plans or old stages.

## Acceptance Criteria
- `tools/rpg_measure/README.md` has a "Scenario first" section. It says: each behaviour claim names a scenario test id or a gap ticket; a stage is only for a whole-world outcome; examples of each.
- `tests/mechanic_scenarios/test_a_starving_orc_at_night_eats_food_nearby.py` (or a similar descriptive name) passes. It starts at night, with one orc at or above the starving line and food within reach, and asserts a meal (a hunger drop with an accepted food transfer) within N ticks. N is a named constant in the test with a one-line reason.
- The same scenario with the food removed shows no meal. This proves the assertion can fail.
- The scenario is deterministic: two runs give the same meal tick.
- The scenario runs in under 10 seconds on the dev host, so it fits the every-PR lane.
- The ticket lists each helper gap with the lines it took, and records the handoff message to testing-planner (or "no gap").
- The PR names its SimQ coverage: none changed; this adds a scenario, not a scorer or gate row.

## Related Tickets
- TCK-20261213-A-BODY-THAT-RESTARTS-THE-SAME-GOAL-OR-ACTION-WITHOUT-PROGRESS-IS-FLAGGED-IN-THE-RUN (item 2 of the same owner go)
- TCK-20261213-EACH-MEASUREMENT-PLAN-STATES-WHICH-STAGE-IS-ITS-LAST (item 3 of the same owner go)
- TCK-20261117-EVERY-WORLD-STARTS-AT-MIDNIGHT-SO-EVERY-SHORT-RUN-IS-DARK (setting the hour in a scenario)
- TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS (a claim of the same shape, food nearby, not eaten)
- TCK-20261122-AN-ARENA-OF-PREDATORS-AND-PREY-SHOWS-HOW-ATTACKED-BODIES-REACT (a scenario-style arena)
- TCK-20260527-COG-PHASE1-HARNESS (done; the YAML ScenarioRunner)
- No duplicate found.

## Related Docs
- docs/testing/test_taxonomy.md §5 (Test Levels: "pick the lowest level that can observe the behaviour")
- docs/plans/test_architecture/reference/milestone_design_notes.md (R2, scenario lane selection)
- docs/plans/test_architecture/reference/architecture_design_notes.md §3.2 (level contracts)
- docs/mechanics/01_entity_anatomy.md (hunger, starving line)

## Related Stored Artifacts
None.

## Related Code Areas
- tests/mechanic_scenarios/ (50 files today)
- tests/helpers/scenario.py, tests/helpers/entities.py, tests/helpers/world_build.py
- src/testing/scenario_runner.py
- tools/rpg_measure/README.md

## Assumptions / Open Questions
- Owning seats: `tools/rpg_measure/**` and `tests/mechanic_scenarios/**` are rpg-planner's. Shared helpers, `tests/architecture/**` and `docs/plans/test_architecture/**` are testing-planner's. `docs/testing/test_taxonomy.md` has no `owns` entry in `registries/session_roles.yaml`; ask testing-planner before editing it, or leave it alone.
- Whether a night start needs a helper or a world spec field. Read TCK-20261117-EVERY-WORLD-STARTS-AT-MIDNIGHT-SO-EVERY-SHORT-RUN-IS-DARK first.
- If the orc does not eat on main, that is a finding: file it, mark the scenario xfail with the ticket id only with the designer's OK, and do not weaken the assertion.

## Durable state, lifecycle and clocks
No durable state. A test and a doc section only.

## Problem
Behaviour claims wait for long multi-seed stages, so a broken rule is found late and at high cost.

## Approach
Write the rule where plans are written, prove it with one real scenario, and hand the helper gaps to testing-planner.

## Revert Path
Revert the commit; the README section and the scenario go.

## Implementation Notes
Absorbed into TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE (owner decision #1093 8030177117). The acceptance criteria above were not worked as written.

## Test Summary
Result: none run under this ticket; the absorbing ticket carries the tests.

## Files Changed
- none under this ticket

## Completion Summary
Closed as absorbed, not implemented as written. The absorbing ticket holds the guide (`tests/mechanic_scenarios/README.md`) and the worked example (`tests/mechanic_scenarios/test_a_hungry_body_eats_food_in_reach.py`). The "Scenario first" section in `tools/rpg_measure/README.md` was not written.
