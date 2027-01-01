---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, the family:** a human and a wolf mother, each with a due litter of three and a father already dead. Final result: every child has the rank a small table in the test says: seed, child number, the parents' ranks, the rank. The table is worked out by hand from the four draws written beside each row and the rule in the plan, never by calling `child_gift`. It holds at least one child each that takes after the better parent, after the other one, keeps the rank, loses one, and is lifted by its own roll. Controls: the same mothers without gifts (own rolls only), and the same with a settings row in which only the lowest rank has odds (all children common). The birth event and the body row read the same field of the body; their unit tests hold them to it, not this scene.
- **Real kernel, the effect:** two brothers of one kind, one common and one gifted, and the same with a second kind; each reaches the next level by a kill. The gifted one placed 2 points more in that level, endurance the same. Control: with all extra points at 0 the totals are equal.
- **Founders:** a compiled world: every body has a gift, more than one rank occurs, the same seed gives the same ranks, the next seed gives others.
- **Every way a body is made** has a gift: extend `test_every_created_body_has_a_start_of_life.py` (compiled, spawned, risen, born, camp). A campaign survivor keeps its rank over an episode, and one from an old record is common.
- **The odds, unit:** 20,000 body numbers fall on the five ranks within a quarter of each row's odds (legendary within half).
- **The family rule, unit, by hand-picked draws:** better parent and other parent; keeps and loses one rank; a legendary parent hands on at most excellent; two common parents and a lucky own roll; the lowest rank does not fall further.
- **Brothers differ:** over many litters, children of one litter do not all share a rank.
- **Neighbouring seeds:** the ranks of bodies 1 to 200 under seeds 42 and 43 are not the same list in another order by pairs.
- **Data only:** a sixth rank in a test catalog is rolled, handed on and counted. Each refusal names its row.
- **Old saves:** a checkpoint with six multipliers on a body and on a pregnancy loads: no gift, reads as common, and a birth from it works. A checkpoint with a rank that has no row is refused, naming the body and the rank.
- **Nobody decides by it:** a search over `src` finds the gift read only by making bodies, births, the level-up choice, saving and the watching code.
- **Twice is once:** `with_birth_gift` on a body that has one returns it unchanged, with another gift too.
- **The page:** a record with the two keys shows them; one without shows no line.
- **Checks:** `tests/unit/core`, `tests/unit/progression`, `tests/unit/engine`, `tests/unit/entities`, `tests/unit/world`, `tests/unit/content`, `tests/unit/observability`, `tests/unit/domains/campaigns`, `tests/unit/tools`, `tests/refactor`, `tests/simulation_quality`, `tests/integration/world`, `tests/integration/optimization`, `tests/integration/observability`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; the frontend's tests; mypy on every changed file.
