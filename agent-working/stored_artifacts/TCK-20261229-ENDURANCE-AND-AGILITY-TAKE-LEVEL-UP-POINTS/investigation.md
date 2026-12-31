---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS
artifact_type: investigation
---

# Endurance and agility take level-up points: investigation

Written at close, from what the build read.

- The choice (`src/engine/level_up_choice.py`) and its schema already take any list of open attributes; only the data, one new reason and its signal were needed.
- A body stores its remembered fight outcomes, `FLED` among them. Being out of breath and blows taken are not stored, so they are no reasons.
- `medium_low` in the species rows is not a signal level; nothing checked the words.
- The `level_up` event carries the points by attribute as they are (`src/observability/shapers/progression.py`), so no event was missing.
- The taste and chance draws are numbered by the attribute's place in `ATTRIBUTE_NAMES`, so strength and vitality keep their draws.
