---
status: historical
layer: combat
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE
phase: done
date: 2026-12-24
tags: [progression]
---

# test_plan — TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE

## Changed expectations (each needs rpg-planner's yes)
- `tests/unit/combat/test_kill_xp_sites.py::test_an_aoe_kill_pays_kill_xp_and_keeps_its_gold`: the monster is an `ACTOR` with no band. Option A keeps 10; option B expects no gold.
- If the service is deleted: `tests/unit/combat/test_combat_rewards.py` and `tests/unit/combat/test_combat_reward_trace.py` test only it and go with it. `tests/integration/combat/test_relation_combat_integration.py` and `tests/mechanic_scenarios/test_passive_death_cause_and_rebirth_defeat_lifecycle.py` mention the module and must be read first.
- If only the fields go: the gold assertions in `test_combat_rewards.py`.

## New tests
- Option A: the table in `plan.md`, an undeclared band, base 0, and that changing the record changes the gold.
- Either option: primary and splash victims both follow the rule; single-target, skill and multi-attack kills still pay no coin.

## Real-kernel scenario (default flags, with a control)
One body submits `AOE_ATTACK` through the real tick and kills a strong victim and a weak one. Control: the same world and seed with a single-target kill, which mints nothing. Measured by the change in total coin and the killer's purse: option A equals the formula, option B is 0. The scenario has to submit the action itself, because no decision in play does.
