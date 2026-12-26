---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
date: 2026-12-26
tags: []
---

# Test plan

Written at close. Planned rows are in plan.md ("Tests", PR 2); the built rows are:

- `tests/unit/quest/test_quest_pursuit.py`: value table, gates, identity match, expiry, suspension exemption.
- `tests/unit/quest/test_quest_offer.py`: the offer rules.
- `tests/mechanic_scenarios/test_a_guild_quest_is_paid_by_the_town.py`: real kernel, human and elf, control with the pursuit bid off.

Not measured: the acceptance rows on the three gate worlds.
