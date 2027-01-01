---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-SKILLS-BY-NATURE-AND-NEED
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, two kinds, learning:** at the same level-up a goblin worker (no hero, wits medium) learns `power_strike`; a troll (wits small) does not. The event names the skill and the source `level`. Control: the goblin from a test catalog whose level list is empty learns nothing.
- **Final result:** that goblin, in a long fight after it learned, deals more damage in the same number of blows than its twin without the skill.
- **Later is not never:** a body with strength 6 at level 2 does not learn it, and learns it at the level that brings it to 8. A body whose points of this very level bring it to 8 learns it now.
- **A chain takes two levels:** a skill that requires another, both offered at the same level: the first comes now, the second at the next level-up, whatever their ids.
- **Set order:** the same skills held in another order give the same answer.
- **`learnable` knows no source:** a unit row hands it an invented offer with the source word `scroll` and no level, and it answers.
- **A saved body:** a checkpoint from before the change loads and keeps its skills.
- **Requirements, unit:** each of the four words, met and not met; the wits band above counts; a list needs all; an empty list is met; a row with two words, or none, or `at_least` on a trait, is refused.
- **Refusals at load:** each names the file and the row. Control: the shipped content loads.
- **Everything can be reached:** for each skill row of the level list and each kind of its wits, computed: what the kind has at birth and after the level points an ordinary body places.
- **Data only:** a test catalog gives trolls Power Strike by editing one row; a troll made from it learns it.
- **No names:** the allowlist row for `EvolutionSystem.evaluate` is gone and the guard passes. No line in `src` calls or defines `verify_skill_legality`.
- **Checks:** `tests/unit/content`, `tests/unit/progression`, `tests/unit/engine`, `tests/unit/combat`, `tests/unit/observability`, `tests/unit/tools`, `tests/simulation_quality`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
