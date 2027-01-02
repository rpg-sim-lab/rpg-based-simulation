---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read from code and data on main with #1499 (magic attack and defence) in, by a read-only helper and rpg-designer. Nothing was run.

- **The sort of an ordinary blow is always physical**, weapon or not (`Blow.sort` in blow_choice, `resolve_attack` in combat). The common blow function already takes a sort, so a magical ordinary blow needs no second formula. The area blow uses physical numbers and is not touched.
- **Reach** is a stored number per body. It comes from the stat profile (`attack_range`: 3 for the mage base, goblin archer, ranger and dragon, 2 for the spirit, 1 for the rest) and is replaced by the range of the weapon in the hand. All readers take the stored number, some with weather and some without, so changing its source changes all of them alike.
- **Time between blows:** 100 readiness, won back by a speed worked out from agility. The same speed pays for eating and harvesting today. Weapons do not change it.
- **`combat_profile`** is named by every archetype, checked at load and read by no fight code. Bodies keep no copy of it; reach, base reach and readiness speed are saved and only recomputed when stats change. Bodies keep `archetype_id`: founders of a named population, spawned bodies, newborns (the kind's newborn archetype, so a mage's child is no mage) and risen bodies. The boss, calamity and territory spawners set none; some such bodies get reach 2 or 3 by their role.
- **`skill_profile`** is a bare name. The healer shares `mage_skills` with the mages.
- **Magic attack** is 8 + half the intelligence for everybody: 10.5 at intelligence 5. The mage's staff attack is 14, the spirit's 18, the dragon's 36, the druid's 4. A magic attack of factor 1 would therefore make the spirit and the dragon weaker than today; the factor in the row has to carry that.
- **Fireball** has range 1.
- **The judgement of strength** (`power.py`) uses the physical attack only: a druid would believe himself nearly harmless and run.
- Magic users in the 12 daily worlds: 4 apprentices, 2 lizardfolk shamans, 2 spirits. No dragonkin.
