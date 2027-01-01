---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST
artifact_type: investigation
date: 2027-01-01
tags: []
---

# Investigation

Read in the source on 2027-01-01 (main e05455a2b7, swing branch at 58a1d42f52); nothing was run. The arithmetic is from data values, not from a world.

## Short answer
- A price for work is a change of data only. Each action row already has `stamina_per_tick`, the code already reads it every tick, and no stamina returns while it is above 0.
- At 0.2 a tick almost nobody is forced to rest: a harvest costs 2 to 5 of 100, a full shift 40.
- "No stamina while a body recovers from a blow" is one condition in `src/engine/apply.py`. But after a swing ends no record is left, so "recovers" needs a definition, and the choice decides whether long fights tire anybody.

## Where work is priced
- `data/content/actions/action_rows.yaml`: harvest_heavy, harvest_light, pick_up, loot, paid_shift (200 ticks), all at 0.0.
- `src/engine/pipeline_phases/body_actions.py`: the start is refused when stamina is below price x length (about line 363); the price is staged on the start tick and every further one, the last included (about 133, 367, 402); the action stops with NO_STAMINA when a tick cannot be paid (about 314).
- `src/engine/action_apply.py:29-31` `costs_stamina(record)`; `src/engine/apply.py:264-272` skips the return while it is true.
- Nothing checks at load that a body can ever pay price x length. A price set too high would make the action impossible without a word.
- `src/engine/compactor.py:125-127` drops a stamina change below 0.1 in its aggressive mode. A price below 0.1 could cost nothing. 0.2 is safe.

## Where stamina returns
| When | Points a tick | Source |
|---|---|---|
| awake, also between two blows | 2.0 | `StaminaComponent`, `src/core/state.py:69-93` (code default, not content) |
| holding a tile or resting awake | 8.0 | the same; `_rests_for_stamina`, `apply.py:155` |
| weakened by hunger or lack of sleep | half | `apply.py`, `rscale` |

A collapsed sleeper is set to HOLD (`sleep_debt.py:84`), so it gets 8.0. That a chosen sleep holds too is presumed, not checked.
Largest stamina: 100 + 5 for each point of endurance above 5, never below 100 (`progression_settings.yaml:37-46`).

## What effort costs today
Walk 1 a tile, run 6 a tile (`walking_settings.yaml`); plain blow 5, area blow 10 (`blow_settings.yaml`); a skill its own cost.
`ATTACK_COST` 8.0 and `HARVEST_COST` 5.0 in `state.py` are used only by `drain_attack` and `drain_harvest` (`rpg_depth.py:57-66`), which nothing in src calls. Bible chapter 01 still states them (lines 180-182), and `docs/core/attributes_and_classes.md` gives a third set.

## What a tired body does
- Below half: the recover goal starts and ends at 0.90 (`recover_settings.yaml`); never beside a threat.
- Below 10 points: out of breath until 30. Slower, no skills, no running, never a graze (`body_states.yaml`).
- Low stamina also weighs in the choice to fight or go on (`decision_settings`).
- It never leads to a collapse; that comes from lack of sleep only.

## Who would be forced to rest, at 0.2 a tick
| Work | Ticks | Cost | To win it back |
|---|---|---|---|
| wood | 10 | 2 | 1 tick idle |
| iron | 15 | 3 | 2 ticks idle |
| longest harvest | 25 | 5 | 3 ticks idle |
| full shift | 200 | 40 | 20 ticks idle, 5 resting |

- A body at 100 ends a shift at 60: above half, no rest. One that begins between 40 and 90 ends below half and rests up to about 12 ticks (from 0 to 90 at 8 a tick). Below 40 the shift is refused.
- A second shift at once leaves 20, a third is refused. That is rare: a shift starts only for a body that cannot buy a meal (`work_shift.py`), and one pays a meal.
- After a shift a body runs 10 tiles instead of 16 before it has none left.
- The share of bodies that start a shift below 90 is not known from data. The before and after world must tell it.
- Strength shortens heavy harvest, so a strong body pays less in total. Endurance gives only a larger pool.

## A blow, on the swing branch
- The blow and its 5 stamina are paid at the START of the swing (`src/engine/domain/combat_actions.py`). The row `blow` has price 0.0 and `bar: fills`, share 0.5.
- The record lasts half the time between blows. Then it is gone, the body may move, and the bar fills for the other half (`src/engine/swing.py`, `src/engine/blow_time.py`).
- The condition belongs in `apply.py` beside `costs_stamina(action)`. The branch does not edit that file.
- At about 10 ticks between blows and 2 points a tick:

| No return during | Net for each blow | Result |
|---|---|---|
| nothing (today) | about +15 | a fight never tires |
| the swing only, or the second half only | about +5 | a fight still never tires |
| the whole time between blows | -5 | out of breath (below 10) after about 19 blows from 100 |

- What can be read without a new saved field: "a swing runs" (the record) and "the bar is not full". The second is also true after eating, changing gear, repairing and failed acts, which spend the bar, and for a new body, whose bar starts at 0. Nothing saved says that the last act was a blow.

## Files and overlap
Price: `action_rows.yaml`, `action_schema.py` or the load check beside it, chapter 01 and tests. Blow: `apply.py`, `action_apply.py`, `blow_settings.yaml` and its schema, chapter 02.

| Branch | Overlap |
|---|---|
| swing | action_rows.yaml, action_schema.py, settings_schema.py, chapter 02. The blow part cannot start before its merge. |
| creature-strikes | chapter 01 now; the speed and price of a blow in its later parts. Its plan wants nobody else to touch the blow while it is open. |
| origin/rpg-ubuntu-refused-visit | none in code: it plans work_shift.py, which this ticket leaves alone. |
| the craft and repair ticket | action rows, action schema |
