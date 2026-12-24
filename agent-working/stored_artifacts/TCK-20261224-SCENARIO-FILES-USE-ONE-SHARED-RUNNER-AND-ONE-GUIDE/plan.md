---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE
date: 2026-12-24
tags: [testing]
---

# Plan: one shared scenario runner, one guide

Design: investigation.md beside this file. For testing-planner's review; no code before it and before the lead's answer on the owner's OK.

## 1. Runner (tests/helpers/scenario.py)
- `run_scenario` gains `governor=` and `executor=`, each a zero-argument factory (a fresh object per run, so two arms share nothing). Default
  `PinnedNormalGovernor` and `LocalSequentialExecutor`. `run_with_control` passes both through.
- `run_with_control` gains a required `check_setup(state, arm) -> bool`, arm "treatment" or "control". Anything but `True` fails (a check that forgets
  to return cannot pass). Both arms are staged and checked before either runs; the message names the arm. An `AssertionError` inside the check is
  re-raised with the arm named.
- `run_with_control` gains `control_rule_off`, a factory of a context manager. The control is then staged with `stage_treatment`, and its kernel is
  built, ticked and shut down inside the context. Giving it together with `stage_control` raises `ValueError` before anything is staged.
- Update the module docstring and the three existing callers of `run_with_control` (two synthetic example files, tests/unit/tools/test_scenario_staging.py).

## 2. Guide
`tests/mechanic_scenarios/README.md`, one page, the nine rules in full. `docs/testing/test_taxonomy.md` section 5 points to it and drops the sentence on
a control arm "only where the claim needs one".

## 3. CI check
`tests/tools/test_mechanic_scenarios_use_the_shared_runner.py`, in the form of test_file_names_carry_meaning.py. An AST scan of every
`tests/mechanic_scenarios/**/*.py` for a call of `Kernel` (name, attribute or import alias). `KNOWN_SELF_BUILT` maps each present file to its reason
(today's files: "older than the shared runner's governor setting"; the decided-flight file: the wolf is held still to show that a predator which does
not move is no approach). Tests: sorted list, no new offender, no stale row, and planted cases on a temporary tree.
Known limit, written in the file: a helper outside the folder that builds the kernel is not seen.

## 4. Worked example
`tests/mechanic_scenarios/test_a_hungry_body_eats_food_in_reach.py`: stage a hungry body with food in reach (tests/helpers/staging.py), control
without the food, setup check for hunger (both) and food (treatment only), trace the first meal tick, run the treatment twice and compare the tick.
The food's form and the meal signal are read from src at implementation; a doubt goes to rpg-planner.

## 5. Records
Close TCK-20261213-EACH-BEHAVIOUR-CLAIM-IN-A-MEASUREMENT-PLAN-GETS-A-MECHANIC-SCENARIO-FIRST into this ticket; mark
docs/plans/mechanic_verification_scenarios_proposal.md historical with one line on what was built.

## Order, PR, undo
Branch testing-scenario-runner from main. Its own PR. No local test run: CI. Tell testing-planner the day before the merge offer, so rpg-planner hears
it; take the row of any branch that merged just before. Undo: revert the PR.

## Acceptance map
AC1 runner test with a faked slow clock (as in tests/unit/engine/test_pinned_governor_is_host_independent.py), plus the positive control with
`governor=ResourceGovernor` showing the fake clock reaches an unpinned run. AC2-3 runner tests. AC4 the check's planted cases. AC5 the example.
AC6 CI. AC7 the guide.

## Questions for testing-planner
1. Guide rule 6 asks two kinds for a rule that holds for every kind. Eating is such a rule, so I would run the example with an orc and a human
   (pytest parameters), not an orc alone as scope item 4 says. Agreed?
2. Factories for `governor=`/`executor=` instead of instances: agreed?

## testing-planner's approval (2026-12-24; these replace the text above where they differ)
1. The example runs an orc and a wolf, not a human (two kinds of people do not count as two). Stage food each of them eats. If a wolf cannot eat
   food lying in reach, ask rpg-planner before changing the scene.
2. Factories: yes.
3. `governor=None` / `executor=None` mean the kernel's own choice; the defaults stay the pinned governor and the local executor. Say so in the
   docstring.
4. In the AC1 slow-clock test the fake delay exceeds the profile's `max_tick_budget_ms` (not raised). If the pin does not make raising that budget
   unnecessary, tell testing-planner; the runner should then cover it.
Also: #1289 (f62bfd528) is in the branch; its border-dispute scenario needs a row. The lead confirmed the owner's OK and logged it on #1093.
