---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK
artifact_type: investigation
tags: [cognition]
---

# Investigation — TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK

Written at close (2026-12-26) from the findings recorded in plan.md; no separate investigation preceded the plan. Source read only, nothing run.

- 30 archetypes; 6 declared a weight, 24 did not.
- A non-strict catalog load drops a record that fails its schema, so a required field alone would remove the archetype silently; the load needs a typed refusal.
- Bodies with no archetype_id have weight 0: the entity generator's runtime spawns, compiled pop_* and trading_pop_0 populations, the classic compile with no context.
- Nine archetypes are in no committed compile context: bandit_cutpurse, dragon_cult_champion, forest_druid, arcane_mage, moon_cult_sorcerer, dwarven_hunter, swamp_troll, town_healer, adventurer_hero.
