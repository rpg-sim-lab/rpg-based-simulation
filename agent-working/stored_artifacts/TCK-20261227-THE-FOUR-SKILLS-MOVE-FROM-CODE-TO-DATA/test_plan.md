---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Same game:** one shipped world, default flags, two seeds, 2400 ticks, the state hash at every 200 ticks: equal before and after. Run by the planner on the finished commit, against the commit it started from. The run also counts skills learned and skill blows struck; where one is 0, the hashes of the two real-tick scenes with `power_strike` and one with `swift_reflexes` are compared as well, or the proof is empty.
- **Values:** the four rows equal today's numbers, written out in the test.
- **Loader:** an unknown effect, a doubled id (strict load) and an unlock naming no skill are each refused with the file or id in the message. A missing skills file is named too. Control: the shipped content loads. Changing a skill's number changes the catalog fingerprint.
- **Accessor:** unknown id gives None; the evasion skill is no active skill; rows are the same objects on a second read and new ones for another catalog; an empty family raises.
- **Level-up math:** a body that knows an evasion skill under another id gets its evasion (the effect decides, not the id); one with a blow skill does not. Two evasion skills give the same sum whatever order they were learned in.
- **Skill choice and blow:** the existing tests of skill blows, wakes, set order and the two real-tick scenes pass with only their import changed.
- **No second table:** a name search in the test finds no `SKILL_REGISTRY` in `src`.
- **Checks:** `tests/unit/combat`, `tests/unit/core`, `tests/unit/content`, `tests/unit/engine`, `tests/unit/progression`, `tests/unit/tools`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
