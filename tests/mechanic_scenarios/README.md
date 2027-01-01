---
status: active
layer: testing
authority: P1
audience: agent
tags: [testing]
---

# Mechanic scenarios

A mechanic scenario is a small scripted run of the real engine that shows one rule happening. This page is the
home of the rules such a file follows. The test level and its placement are in
`docs/testing/test_taxonomy.md` section 5.

## The nine rules

1. Real engine and the game's default feature flags. Another flag needs a reason in the file.
2. Stage before the first tick only. Nothing is forced during the run.
3. Check in both runs that the scene is really there, and that the control lacks only the condition under test.
4. Check what the rule promises, for example that the strike lands. If the next step belongs to another rule,
   name that rule and stop.
5. A control with exactly one difference is required for a behaviour PR. For a rule that forbids something, the
   control shows the forbidden thing happening.
6. A rule for every kind is run with at least two kinds, normally a human and a wolf, plus an orc where
   hostility matters. The two must differ in the property the rule reads. Two kinds of people do not count. A
   rule about one property needs a body with it and one without.
7. "Nothing happened" counts only if the same file shows that the scene can produce it.
8. One seed, unless chance decides the result. Then three fixed seeds, and each must pass.
9. If the wait is long, stage closer to the result. Do not raise the tick limit until it passes.

## How to write one

| Need | Use |
|---|---|
| A world | `compile_world` (`tests/helpers/scenario.py`) |
| A body, its needs, place, time, food | `tests/helpers/staging.py` |
| One run | `run_scenario` |
| Treatment and control | `run_with_control`: a second staging (`stage_control`) or one rule switched off (`control_rule_off`), never both |
| Scene check (rule 3) | `check_setup(state, arm)`, required by `run_with_control` |
| Several kinds or seeds | `pytest.mark.parametrize` |

A run made by these helpers does not depend on the host's speed. A scene that changes something between
two ticks steps `scenario_kernel` itself. Do not build a `Kernel` in a scenario file:
`tests/tools/test_mechanic_scenarios_use_the_shared_runner.py` fails on a new one.

Worked example: `test_a_hungry_body_eats_food_in_reach.py`.
