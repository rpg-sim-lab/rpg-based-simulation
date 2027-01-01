---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, two kinds:** a wolf and an orc, one kill short of level 2, both reach it (the arrangement of the scene for the level-up choice). Final result: the attributes grew by 11 and by 13 in all, endurance by 2 in both. Control: the same two from a test catalog without the field grew by 12 each.
- **What it buys:** after ten levels at once, the troll's full health plus attack stands further above its start than the human's with the same placing.
- **Table, unit:** every kind of the shipped catalog, its points of one level: the six numbers of the plan, 12 for all others, read from the settings and not written twice.
- **Several levels at once:** three levels give three times the points of one.
- **The general number is still one number:** a test catalog with 6/6/2 gives a kind without the field 14, and leaves the orc at 13.
- **Refused:** a kind with 2 points, naming the file and the row.
- **Tests that pin 12** stay true for their human bodies; those that use a goblin, wolf, orc, elf, troll or dragonkin follow the table.
- **Checks:** `tests/unit/content`, `tests/unit/progression`, `tests/unit/engine`, `tests/unit/quest`, `tests/unit/tools`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
