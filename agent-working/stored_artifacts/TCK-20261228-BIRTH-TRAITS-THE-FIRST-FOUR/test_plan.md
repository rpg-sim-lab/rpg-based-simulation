---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

First pull request:

- **Real kernel, default flags, a compiled world:** a founder mage has `magic_sensitive`, equal to a spawned one of the same archetype; every founder's traits equal its profile's. At the same level-up to 10 the mage learns Fireball and a founder farmer does not. Control: before the change the mage has no trait (say the red result in the report).
- **Nobody else notices:** a row lists every trait id beside the words the three other readers look for; no word is shared.
- **A saved body** that knows Fireball keeps it.

Second pull request:

- **Real kernel, default flags, twins:** for each of the four traits, a body and its twin without it, of two kinds, run through a real recalculation (a level, a wound). Final result: they differ in exactly that stat, by the share, and in no other field but the gift and what follows from the stat. Control: a share of 0.
- **A fight:** the body with strong arms brings the same enemy down in fewer blows than its twin, or does more damage in as many.
- **The finish line** as in the plan: five pairs, the table of health and attack, how many are apart, the same pairs with talent and traits off beside it, the share of fifty pairs, and the two fights told as behaviour. The commit with the seeds and the pair rule is older than the first commit of code.
- **At birth and after:** a body's stats at birth equal those of an immediate recalculation without gear, for every trait and every kind of the catalogue. Left out by name: the campaign runner's heroes, who have no final stats of their own at birth. Ten recalculations in a row change nothing.
- **With gear and wounds:** the share acts on the weapon's bonus too, and not on the loss by a wound.
- **The draw, unit:** each trait appears in 2 to 4 of 100 of 20,000 parentless bodies; a carrier parent gives it to about 32 in 100; never two on one stat, never more than three; thick hide and thin skin win equally often when both hit; the order of the rows changes nothing; a fifth row in a test catalog changes no draw of the first four, for 20,000 bodies: the same rows hit with the same numbers. (Which hits a body keeps may change where the fifth takes the same stat.)
- **Small numbers:** a table for defence 0 to 6 with both hide traits, by the rounding rule, with the rows "defence 0 with thin skin gives 0" and "defence 0 with thick hide gives 0"; attack and health of 1 stay at least 1.
- **Kinds:** a row limited to one kind never appears on another, and is not handed on to one.
- **Refusals** each name the row. A checkpoint from before loads with no traits; one of them holds a pregnant mother with the father's gift, and her birth works. A saved trait without a row is refused by name. A campaign survivor keeps its traits, and its stats after the rebuild carry the share once.
- **The potential** of a gifted human with strong arms is 123; with thin skin, 108.
- **Nobody decides by it:** the guard on the readers of the gift gets one reader more, the stat calculation.
- **Checks:** `tests/unit/progression`, `tests/unit/core`, `tests/unit/combat`, `tests/unit/engine`, `tests/unit/entities`, `tests/unit/world`, `tests/unit/worldbuilding` if it exists, `tests/unit/content`, `tests/unit/observability`, `tests/unit/domains/campaigns`, `tests/unit/tools`, `tests/integration/content`, `tests/integration/world`, `tests/integration/optimization`, `tests/mechanic_scenarios`, `tests/architecture`; the frontend's tests; mypy on every changed file.
