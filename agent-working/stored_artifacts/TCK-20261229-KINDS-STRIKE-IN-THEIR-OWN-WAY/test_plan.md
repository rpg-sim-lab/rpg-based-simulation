---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, three kinds:** a wolf, an orc and a spirit, made through the production paths, each in a long fight. Final result: their fight marks carry `bite`, `HEAVY_STRIKE` and `arcane_burst` about one blow in six, and the enemy falls in fewer blows (or loses more health in the same number). Control: the same three from a test catalog with `natural_skills` removed carry none and need more blows.
- **The orc with both strikes:** both land, each on its own rest, and the total stays near a third more than plain blows alone.
- **Every way a body is made:** a compiled founder, a catalog spawn, a newborn, a risen body, a camp spawn and the old guard of a kind with a natural strike all have it. One row each. A campaign survivor keeps exactly its saved skills.
- **A sixth way:** the guard on the start of a life also asks for the natural skills, so a new place that forgets them fails.
- **A saved body:** a wolf from a checkpoint before the change learns Bite at its next level with the source `natural`.
- **Refusals at load:** a kind offering an unknown skill, and one offering a skill whose trait it lacks; each names the file and the row. Control: the shipped content loads.
- **No double counting:** wolf 12 and orc 18 on defence 4: the plain blow is 6 and 12 as before, the strike 12 and 28, by the shared formula.
- **Data only:** a test catalog gives trolls Heavy Strike by editing two rows; a troll made from it has it.
- **Checks:** `tests/unit/content`, `tests/unit/progression`, `tests/unit/combat`, `tests/unit/entities`, `tests/unit/world`, `tests/unit/domains/campaigns`, `tests/unit/observability`, `tests/unit/tools`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
