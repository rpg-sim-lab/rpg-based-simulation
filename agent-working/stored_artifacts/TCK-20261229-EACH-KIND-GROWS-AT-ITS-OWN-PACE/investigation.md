---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 and on the level-up branch (814d298fbe). Nothing was run.

## Where the points come from

- `attribute_gain_per_level` in the progression settings: strength 5, vitality 5, endurance 2, one set for everybody. Sum 12.
- `choose_level_up_growth` (`src/engine/level_up_choice.py`): what is not open to choice (endurance) grows as written; the gains of the open ones are summed and the body places that many points by weight. `EvolutionSystem.evaluate` applies the answer; the `level_up` event carries it.
- The gains also serve as the starting weight of each open attribute. Another sum does not change the weights.
- No other place in `src` or the frontend writes 12 or 5/5/2. Tests do: `test_progression_settings_in_data.py`, `test_level_up_growth.py`, `test_progression_regression.py`, `test_level_up_split_follows_bravery_through_the_real_tick.py`.

## The kinds

The species file has 14 kinds. The owner's page gives a number to six; the design says 12 for the rest.

## What a point is worth

Attack gets half of strength; health gets twice vitality; defence 0.3 of vitality. One point a level more, over nine levels, is 9 points: about 4 attack, or 18 health and 3 defence. The dragonkin's 8 more a level are 72 points at level 10: about 18 attack and 72 health and 11 defence if split evenly.
