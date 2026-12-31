---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS
artifact_type: test_plan
---

# Endurance and agility take level-up points: test plan

Written at close; it follows the steps of plan.md.

- Units (`tests/unit/progression/test_level_up_growth.py`): four open attributes; flights alone and fights alone; a flight pushes nothing through fights; the tie order; all 12 points and another total; the old bravery table with the two attributes closed.
- Data checks (`tests/unit/progression/test_progression_settings_in_data.py`): the new values; a species word that is no signal level stops the load.
- Real kernel (`tests/mechanic_scenarios/test_a_body_places_its_level_up_points_by_its_life.py`, two kinds): a human that fled against one that won; a wolf does not care; a bold and a careful human; each with the two attributes closed as control.
- Regression: progression, content, engine, quest, core, observability, architecture and the level-up scenes.
