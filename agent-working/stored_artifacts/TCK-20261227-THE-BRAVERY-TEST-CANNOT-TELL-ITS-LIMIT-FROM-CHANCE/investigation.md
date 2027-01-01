---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE
artifact_type: investigation
date: 2027-01-01
tags: [testing]
---

# Investigation: where bravery decides, 2027-01-01

Read from the code at 6055b3fda; nothing was run. Threshold numbers are hand arithmetic from the data.

## The unreliable test
`test_bravery_quartile_combat_rate_2x` measures the share of 400 ticks in which a hero's current project is `combat_engage`. That project is written when a body **starts** on another (or goes to a reported danger) and stays while the fight runs. A mere answer to an attacker is mostly not counted. So the scene is about starting.

## Starting on a body that did nothing
- Resolve = (0.6 + 0.8 x bravery) x (0.7 + 0.3 x stamina share); the weight of striking is resolve x the win factor of the strength gap. The weight of keeping away comes from caution, which is not bravery (`src/core/decision_bids.py`, numbers in `data/content/strategy/decision_settings.yaml`).
- Motive = 40 + 40 x bravery + 20 x stamina.
- The larger total wins; nothing is drawn. A target is offered only if striking beats keeping away (`src/engine/decision/decide.py`, `beats_keeping_away`).
- The score of the goal is then multiplied by 1 + 0.5 x bravery. This 0.5 is in code (`src/ai/personality.py`), not in data.

## The odds are bands
`judge_power` compares power bands, not a chance of winning: weaker, equal, one band stronger, two bands stronger. An in-between row is therefore a gap at which the switch lies between bravery 0 and 1. At full stamina and caution 0.8: weaker and equal all start, one band stronger switches near bravery 0.66, two bands stronger none.

## What exists
No scene compares two braveries. Nearest: `test_a_slowed_body_turns_to_fight_sooner.py` (way out, hopeless row, one bravery), `test_a_child_starts_fewer_fights_through_kernel.py` (an unprovoked start at five tiles).

## Traps
- With a wild creature on either side a start needs an earlier act or hunger: use peoples for the start rows.
- The foe's band is a belief about its kind unless the observer knows it: read the gap through `judge_power`, never from the built numbers.
- Wounds, hits and the head start of a held action shift later choices: judge the first choice.
- "Neither fights" needs a real way out; a cornered body strikes at any bravery.
- Settings are cached and imported by name; patching one module misses others.
