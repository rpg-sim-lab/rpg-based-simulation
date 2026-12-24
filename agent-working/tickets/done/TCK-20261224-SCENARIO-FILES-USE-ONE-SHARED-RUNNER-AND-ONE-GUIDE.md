---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE

## Title
Mechanic scenario files use one shared runner and one short guide

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R2

## Estimate
files 12; src none; layers 1

## Request Summary
Source: owner decision #1093 8030177117 (one pattern for the small scripted runs), scoped by testing-planner with rpg-planner. Status: ready, after #1300 and #1301. The agreed design is the stored investigation of this ticket; it holds the nine rules in full.

44 of 54 scenario files start the engine themselves. The main cause: the shared runner cannot take a governor or an executor, and the default governor reads wall-clock signals.

## Scope
1. `tests/helpers/scenario.py`:
   - `PinnedNormalGovernor` and `LocalSequentialExecutor` become the default, with `governor=` and `executor=` as two separate overrides.
   - `run_with_control` accepts a control that switches one rule off (a context manager entered around the control arm only), as an alternative to a different staging. Giving both is refused, because the arms may differ in one thing only.
   - `run_with_control` requires a setup check. It runs on the staged state of each arm before the first tick and is told which arm it reads, so that the condition under test is checked as present in the treatment and absent in the control. When the control switches a rule off, the same check applies to both.
2. A one-page guide, `tests/mechanic_scenarios/README.md`, with the nine rules. `docs/testing/test_taxonomy.md` section 5 points to it and drops "a control arm only where the claim needs one".
3. A CI check, in the form of the existing known-offender lists: a file under `tests/mechanic_scenarios/` that builds its own `Kernel` fails unless it is listed with a reason. A row that no longer applies fails too. The row of the decided-flight file says why it edits the state each tick: the wolf is held still to show that a predator which does not move is no approach.
4. One worked example: a hungry orc eats when food is in reach, and does not when the food is removed.
5. Close TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST into this ticket, and mark `docs/plans/mechanic_verification_scenarios_proposal.md` historical with a line on what was built.

## Out of Scope
- Converting existing scenario files: they move when they are next edited.
- A hook that changes the state between ticks.
- Any change to `src/`, the arena or the full-world runs.

## Acceptance Criteria
1. A run with the default settings gives the same final hash with and without injected slow wall-clock signals.
2. Tests show that a rule is switched off in the control arm only and is back on afterwards, also when the arm fails.
3. A scene whose setup check fails in either arm stops before the first tick with a message that names the arm.
4. The CI check has planted cases: a new self-built file fails, a listed one passes, a stale row fails.
5. The worked example passes in both arms and gives the same meal tick twice.
6. All present users of `run_scenario` and `run_with_control` are green; the PR body lists any hash or value that moved.
7. The guide is one page and is the only home of the nine rules.

## Related Tickets
- TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST (absorbed)
- TCK-20261009-PINNED-NORMAL-GOVERNOR-SHARED-TEST-HELPER (done)

## Related Docs
- `docs/testing/test_taxonomy.md`
- `docs/plans/mechanic_verification_scenarios_proposal.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE/investigation.md`

## Related Code Areas
- `tests/helpers/scenario.py`, `tests/helpers/kernel_pinning.py`, `tests/helpers/staging.py`
- `tests/mechanic_scenarios/`, `tests/tools/test_file_names_carry_meaning.py` (the pattern for the list)

## Assumptions / Open Questions
- Open branches may add self-built files (#1289, #1275, spawn personality, sidestep, R3c, level-up, rest-here). Tell rpg-planner the day before the PR is offered for merge; the PR takes the row of any branch that merged just before it.
- That about 40 of the 44 files could use the runner afterwards is an estimate from reading; none was converted.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
Seats write their own small simulation each time, because the shared runner cannot give a result that is independent of the machine's speed.

## Approach
Complete the existing runner, write down once what a scenario must prove, and stop new copies in CI.

## Revert Path
Revert the PR; no existing scenario file is converted in it.

## Implementation Notes
- `tests/helpers/scenario.py`: `run_scenario` takes `governor=` and `executor=` factories (default pinned and sequential; None is the kernel's own choice). `run_with_control` requires `check_setup`, stages and checks both arms before either runs, and takes `control_rule_off`.
- The example's food is a carcass with `raw_meat` one tile away: an orc's and a wolf's body models both take meat, and `eat_at_corpse_in_place_update` eats it where it lies.
- The pin makes raising `max_tick_budget_ms` unnecessary by reading: the pinned governor zeroes the signals, and a budget overrun is telemetry only.
- Beyond the plan: the proposal's row in `plans_tracking.md` now says `historical`; the CI check accepts an import alias as planned and has a planted case for each call form.
- The absorbed ticket's `tools/rpg_measure/README.md` "Scenario first" section was not written (not in the plan; an rpg-owned file).

## Test Summary
CI green on PR #1306 at 1586ae631 (21 pass, 5 skipped; Scenario lane included). No local run. The first CI run failed once: the example's first world had no orc, so it moved to `frontier_extended`. No hash or value of an existing `run_scenario` user moved.

## Files Changed
- `tests/helpers/scenario.py`
- `tests/mechanic_scenarios/README.md` (new)
- `tests/mechanic_scenarios/test_a_hungry_body_eats_food_in_reach.py` (new)
- `tests/mechanic_scenarios/synthetic_examples/test_scenario_helper_examples.py`
- `tests/mechanic_scenarios/synthetic_examples/test_staging_examples.py`
- `tests/tools/test_mechanic_scenarios_use_the_shared_runner.py` (new)
- `tests/unit/tools/test_scenario_runner_arms_and_pinning.py` (new)
- `tests/unit/tools/test_scenario_staging.py`
- `docs/testing/test_taxonomy.md`
- `docs/plans/mechanic_verification_scenarios_proposal.md`
- `docs/plans/agent_infrastructure/plans_tracking.md`
- `agent-working/tickets/done/TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST.md` (moved from todos)
- `tests/mechanic_scenarios/test_a_decaying_body_leaves_its_goods.py` and `test_deep_land_kills_two_kinds_in_the_same_time.py` (arrived on main; setup checks added), and `test_an_answered_cry_is_kept_when_the_report_list_is_full.py` (setup check and known-list row)
- this ticket
- `agent-working/stored_artifacts/TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE/` (`investigation.md`, `plan.md`, `test_plan.md`, written before implementation)

## Completion Summary
The shared scenario runner now runs independently of host speed, can switch one rule off in the control arm and requires a setup check. The guide, the CI check against new self-built files (46 listed) and the orc and wolf eating example are written. No file under `src/`, `data/` or `config/` changed; all seven acceptance criteria are met on CI. TCK-20261213 is absorbed and has no working-log row of its own.
