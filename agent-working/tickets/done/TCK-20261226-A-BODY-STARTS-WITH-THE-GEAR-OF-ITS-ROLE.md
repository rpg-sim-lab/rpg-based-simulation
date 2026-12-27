---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE
phase: done
date: 2026-12-26
tags: [content]
---

# TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE

## Title
A body starts with the gear of its role

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 10; src S; layers 2

## Request Summary
Placed heroes and raiders carry no weapon. Give each the gear of its role (owner decision #1093 8067514804): iron sword and leather armour
for heroes, a rusted sword for goblin raiders and orc brutes. Plan and rulings (rpg-planner, 2026-12-26): stored_artifacts `plan.md`.

## Scope
1. A recipe body gets the coin and items of the inventory profile its own recipe names; an id the catalog lacks fails at load.
2. `raider_kit` (rusted_sword 1, goblin_token 1; gold 5) for goblin_raider and orc_brute.
3. `adventurer_kit` (iron_sword 1, leather_armor 1; gold 0) on the 3 hero recipes; resolved compile contexts regenerated.

## Out of Scope
New bows or an archer hero; moving the two staff rows of `core/items.py` to content; the label row's `hero_pocket`; merchants and scouts; the `town_hero` rows (PR #1412).

## Acceptance Criteria
- [x] A recipe body carries its recipe's profile items on the classic compile and the spawner; an unknown id fails at load.
- [x] Goblin raiders and orc brutes start with a rusted sword and keep their gold and token.
- [x] Heroes start with an iron sword and leather armour, no gold or potion.
- [x] Townspeople, animals and scouts are unchanged.
- [x] In a real kernel a hero and a raider wear the kit and hit for more.

## Related Tickets
- TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES (stacked on it)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED (its flag stays)

## Related Docs
- docs/mechanics/02_combat_laws.md, docs/core/items_and_inventory.md, the assembly contract, intentional_divergences.md (all with the data rows)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/ (plan.md, investigation.md, test_plan.md)

## Related Code Areas
src/worldassembly/, src/worldbuilding/founder_content.py, data/content/

## Assumptions / Open Questions
Needs PR #1412: item 3 (the hero rows sit beside its `town_hero` fields). The code does not need it; item 2 does not either. Merges after
the wear-gear PR and #1412.

Ruling (rpg-planner, 2026-12-26), "what a role fights with": `wooden_staff` and `apprentice_staff` get range 3 (was 2), atk unchanged. This
is the reach the item rule (`core/items.py`, magic or ranged weapon without its own row) gives a magic weapon. The two staffs are the only
weapons content tags `magic` today (`frost_focus` is a trinket), so there is no other magic weapon to compare with.
`core/items.py` wins over `core/registries.py`, which sets only tags and class fit for the staffs, no range.

Tuning rows: `src/core/items.py:76` and `:92` join the rows-to-content work due 2027-01-31
(TCK-20261225-THE-440-UNRULED-TUNING-ROWS-ARE-EACH-RULED-BY-2027-01-31). They are not rows of `tuning_literal_allowlist.yaml`, so that
allow-list is not edited.

Accepted knock-on, for the PR body under "Behaviour change": with a staff, `town_healer` and `forest_druid` go from attack 4 to 9 (wooden
staff) and reach 1 to 3.

## Durable state, lifecycle and clocks
No new durable field: the existing inventory is filled at world creation.

## Problem
Heroes and raiders fight bare-handed. A recipe could name an inventory profile, but nothing applied it.

## Approach
The assembly context takes coin and items from the recipe's own profile; both build paths apply them. Left out: role default profiles.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
Step 1 (code only). `worldassembly/recipe_inventory.recipe_purse` fills the label-only profile; `founder_content.with_profile_inventory`
is shared with the spawner's legacy guard, which applied no inventory (deviation in plan.md). No body's items change with today's data: no
recipe names a profile. Data rows (items 2 and 3) are not written in that step.

Step 2 (data, after main `c9100ff92`). `raider_kit`, `adventurer_kit` on the 3 `hero_adventurers` recipes, divergence 2.321. The `town_hero` recipe in `standard_villagers` is left bare: no world takes it.

Staff reach: a scene, `test_a_staff_keeps_a_casters_reach.py`, covers it. The `old_rule` arm of `test_a_wounded_archer_keeps_its_reach.py`
is unchanged: from source, a body puts gear on only when it has nothing to compare (`tactical._act_at_hand`), and the foe is beside or
chosen for the whole of that run, so the shaman does not put on its staff. Not run.

## Test Summary
q924 on c707425b3, no marker filter: mechanic scenarios 840 collected, 835 passed, 5 xfailed; unit 3250/3250; integration 351/351; architecture 409/409; mypy 0 new; import contracts 17 kept; code health OK.

## Files Changed
- src/worldassembly/recipe_inventory.py
- src/worldassembly/resolver.py
- src/worldassembly/entity_spawner.py
- src/worldbuilding/founder_content.py
- tests/unit/worldassembly/test_recipe_inventory_profile.py
- agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/test_plan.md
- src/core/items.py
- tests/mechanic_scenarios/test_a_staff_keeps_a_casters_reach.py
- agent-working/tickets/todos/TCK-20261225-THE-440-UNRULED-TUNING-ROWS-ARE-EACH-RULED-BY-2027-01-31.md
- data/content/entities/entity_archetypes.yaml
- data/content/entities/inventory_profiles.yaml
- data/content/world_modules/hero_adventurers.yaml
- tests/helpers/lone_strike.py
- tests/mechanic_scenarios/test_a_hero_and_a_raider_wear_the_gear_of_their_role.py
- docs/core/items_and_inventory.md
- docs/mechanics/02_combat_laws.md
- docs/world/assembly_contract.md
- docs/guidelines/intentional_divergences.md

## Completion Summary
A recipe's own inventory profile reaches both build paths and an unknown id refuses the load. Heroes start with an iron sword and leather armour,
goblin raiders and orc brutes with a rusted sword; staffs tagged magic reach 3.
