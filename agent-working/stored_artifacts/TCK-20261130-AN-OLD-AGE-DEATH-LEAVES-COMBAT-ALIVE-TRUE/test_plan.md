---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE
phase: open
date: 2026-12-25
tags: []
---

# Test plan

- Kernel scenario (`test_an_old_age_death_leaves_a_dead_body.py`): person with an heir, wolf without one, undead (no meat) at maximum age; control one tick younger; two ticks later still dead with one corpse.
- Unit (`test_old_age_ends_the_life.py`): no hit written; a blow on the death tick keeps its own damage; ties (fatal drain, killing blow, young starving body).
- Ledger: the old-age source, with and without a blow.

## Changed expectations
All follow from the ruling of 2026-12-25 (rpg-planner approved).
1. `test_estate_is_what_the_dying_body_still_holds`, 12 old-age rows: one corpse (was none), holding meat only; `_goods` docstring.
2. `test_the_heir_gets_what_the_dying_body_still_holds`: one corpse per dead actor, meat only (was no corpse); the goods-conserved total subtracts the corpses' own meat.
3. `test_death_ends_live_projects`: the old-age body reads not alive; renamed `test_an_old_age_body_ends_its_projects`.
4. `test_dead_body_takes_no_passive_heal`: the law flags OLD_AGE too (the ticket orders it); its pipeline test asserts the dead body.
