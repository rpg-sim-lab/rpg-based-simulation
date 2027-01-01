---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST
artifact_type: test_plan
date: 2027-01-01
tags: []
---

# Test plan

Scenes run through the real kernel with default flags (`run_scenario`), two kinds or more, and judge the final state. Expected numbers are read from the content rows, so a changed value does not break a scene.

## Scenes: work (human and goblin)
1. A full shift from full stamina: at the end it is lower by price x ticks and the wage is paid. Control: the same body, idle for the same time, is full.
2. A harvest costs its price x its ticks, and the goods arrive. Control: a row priced 0, where stamina returns during the work.
3. A body that cannot pay a whole shift, poor and hungry: it rests, then works, then eats, and is alive at the end. Control: a rested twin works at once. (Restate it if design point 6 says otherwise.)
4. The row alone is changed (double the price): the body ends with less by that much.
5. A hard hit stops the work: only the ticks done are paid for, and stamina returns afterwards.

## Scenes: blows (two kinds that fight; after the swing is merged)
6. Two bodies fight for many blows: at the end both have less stamina than twins under the old setting, by the amount of the chosen form. Control: the setting turned off gives the numbers of before.
7. Only with form (c): a long fight leaves a body out of breath, and it can then use no skill. Control: a short fight does not.
8. After the fight the return starts again and reaches the full pool.
9. A body that ate, changed gear or was just born, and never struck, gets its stamina back as before (or as design point 2 decides).
10. From a fight straight to work, then idle: stamina returns after the work.

## Unit tests
- The one question "does it return now": priced action, unpriced action, swing, recovery, idle, HOLD, weakened by hunger.
- Load: price x length above the smallest pool stops it; a price below the compactor's limit stops it; the longest worked thing counts. The messages name the file and the row.
- The start tick and the last tick are both paid: exactly price x ticks.
- The shipped price survives the compactor's aggressive mode.
- The same seed gives the same hash; an old checkpoint loads.

## Restated
- `tests/mechanic_scenarios/test_the_game_follows_a_changed_action_row.py`: its control takes the shipped heavy harvest as a row without a price. It sets the price to 0 itself from now on.
- `tests/unit/core/test_rpg_depth.py`: where it tests the two unused functions that are removed.

## Must stay green
- `tests/mechanic_scenarios/test_an_exhausted_hungry_body_eats_between_its_shifts.py`
- `tests/mechanic_scenarios/test_treasury_upkeep_pays_a_town_wage.py`
- `tests/mechanic_scenarios/test_a_shift_stopped_halfway_pays_its_part.py`
- `tests/mechanic_scenarios/test_a_body_at_work_through_the_kernel.py`
- `tests/unit/engine/test_body_actions.py`, `tests/unit/content/test_action_rows.py`
- the scenes about running and breath, and the swing scenes

A red one here is a finding, not a number to change.

## Answers of 2027-01-01 (see plan.md)
- Form (c): the whole time between two blows. Scenes 6 and 7 stand as written.
- A body that ate or changed gear gets nothing back until its bar is full again: scene 9 asks that it does get its stamina back then. A newborn starts full.
- No world runs before the merge; the daily worlds on main show the rest (#1093 8024911069).

## Before the PR
The whole trees `tests/unit`, `tests/integration`, `tests/mechanic_scenarios` and `tests/tools` (a changed value reaches far), mypy, the code-health gate, `tests/architecture`, `tests/simulation_quality` and the slow files of combat and the economy.

## Watch
Watch: after a day of work bodies rest a little more, and a long fight slows its fighters. Wrong if: towns stop working, bodies starve beside paid work, or a body that never fought does not get its breath back.
SimQ coverage: no claim yet; measure an anchor sample first. What no scorer sees is named in the PR body.
