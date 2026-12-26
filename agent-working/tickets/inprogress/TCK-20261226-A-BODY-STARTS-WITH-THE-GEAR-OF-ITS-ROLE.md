---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE
phase: open
date: 2026-12-26
tags: [content]
---

# TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE

## Title
A body starts with the gear of its role

## Status
INPROGRESS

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
New bows or an archer hero; the label row's `hero_pocket`; merchants and scouts; the `town_hero` rows (PR #1412).

## Acceptance Criteria
- [ ] A recipe body carries its recipe's profile items on the classic compile and the spawner; an unknown id fails at load.
- [ ] Goblin raiders and orc brutes start with a rusted sword and keep their gold and token.
- [ ] Heroes start with an iron sword and leather armour, no gold or potion.
- [ ] Townspeople, animals and scouts are unchanged.
- [ ] In a real kernel a hero and a raider wear the kit and hit for more.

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
recipe names a profile. Data rows (items 2 and 3) are not written yet.

## Test Summary
Result: no pytest run. Static only: code-health OK, mypy gate no new error, import contracts 17 kept.

## Files Changed
- src/worldassembly/recipe_inventory.py
- src/worldassembly/resolver.py
- src/worldassembly/entity_spawner.py
- src/worldbuilding/founder_content.py
- tests/unit/worldassembly/test_recipe_inventory_profile.py
- agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE/test_plan.md

## Completion Summary
Code step only: a recipe's own inventory profile now reaches both build paths and an unknown id refuses the load. The data rows and tests in
a real kernel remain.
