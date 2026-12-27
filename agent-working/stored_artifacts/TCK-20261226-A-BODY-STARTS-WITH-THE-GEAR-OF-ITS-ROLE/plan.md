---
status: active
layer: world
authority: P1
artifact_type: plan
audience: agent
ticket_id: TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE
phase: open
date: 2026-12-26
tags: [content]
---

# Plan: role start gear (own PR, after wear-gear). Read at 4af9175a0 and PR #1412 (open); nothing run.

## Bow: it exists and is worn
- `basic_bow` (world/items.yaml): weight 3, value 15; src/core/items.py gives atk+4, range 3, main hand.
- Wear: standard/small/large humanoid have the weapon slot, wear_min_gain 0, wear_reach_loss 6. Bare slot scores 0.
  Bow = 4 - 6*max(0, own reach - 3). Reach 1 or 3, bare hands: 4 > 0, worn. Atk +4, move_cost +0.6.
  Reach 1 becomes 3; reach 3 stays 3. Longer reach earns nothing, but atk_bonus alone is enough.
- Reach 3 with bow AND iron_sword: sword 10-12 = -2, bow 4: bow. Rusted sword at reach 3 = -9, never worn. Worn only when the body has nothing to compare (eat first).

## Who (by data role; archetype `role`)
| role | archetypes (reach) | placed | gets | score / fight effect once worn |
| raider | goblin_raider (1), orc_brute (1) | yes | rusted_sword | atk +3, move +0.6 |
| guard | frontier_guard (1) | yes | unchanged: iron_sword + leather_armor | atk +10, def +5, move +2.2 |
| adventurer = role `hero` | heroes = #1412 `town_hero` (label only); adventurer_hero (1), unplaced | yes | iron_sword + leather_armor | atk +10, def +5, move +2.2 |
No raider, guard or hero has reach > 1: **under this ruling nobody in these three roles is an archer; the bow goes to no new body.**
Archers that exist: forest_ranger (role ranger, 3) and dwarven_hunter (role hunter, 3, unplaced) already carry basic_bow
(ranger_pack). goblin_archer (role scout, 3, placed) has no bow. role_family `adventurer` = hero AND hunter,
and hunter includes bandit_cutpurse (reach 1), so "adventurer" must be read as role hero.
## Data changes
- inventory_profiles.yaml: `raider_kit` {rusted_sword 1, goblin_token 1; gold 5}; `adventurer_kit` {iron_sword 1, leather_armor 1; gold 0}.
- entity_archetypes.yaml: goblin_raider, orc_brute -> raider_kit. Leave goblin_looter_pouch (also scouts, goblin_archer, cutpurse).
- hero_adventurers.yaml: `inventory_profile: adventurer_kit` on the 3 hero recipes (no module recipe sets this field today).
- Regenerate resolved compile_contexts.
## Code change (one, needed)
- worldassembly/resolver.py, non-archetype / label-only branch: the recipe's `inventory_profile` is read into inventory_seed
  and then nothing uses it; no starting_items are set. Set starting_items/gold from the RECIPE's own field only.
- Not from the label row: town_hero names hero_pocket (potion + 100 gold), and merchant/scout label rows would start
  delivering goods too. Flag stays; traits unchanged. Changing data alone does nothing for heroes.
- Archetype route (raiders, guards) already works (founder_content, spawner contract_builder); newborns get none.
## Fight effect (ch.02 int(a^2/(a+2d+1)), min 1; spawn stats, attributes ignored)
- Hero 10/0 -> 20/5: vs goblin raider (10/2) hit 6 -> 16. Raider with sword (13) hits kitted hero (def 5) for 7, orc (21) 13.
  Unkitted today: goblin hits hero for 9, orc 17.
- Raider vs worn guard (def 9): goblin 3 -> 5, orc 8 -> 11.
- Bow, for reference: ranger 13 -> 17: vs goblin raider 9 -> 13, vs orc 7 -> 10, vs guard (spawn def 4) 7 -> 11.
- Rebase on wear-gear: kits go straight on at the first idle turn, so this PR does move damage and move speed.
## Tests
- resolver: recipe field reaches starting_items; label-only merchant/scout unchanged; no field = unchanged.
- compile: heroes and raiders carry the kit on both build paths (classic compile + spawner); townspeople, animals, scouts none.
- wear: bare reach-1 and reach-3 bodies choose basic_bow; reach-3 with bow + sword chooses bow.
- kernel scenario: hero and raider wear the kit and hit for more. All of tests/unit, integration, mechanic_scenarios; SimQ anchors.
- Docs: ch.02, items_and_inventory, assembly_contract, divergence entry. Note on TCK-20261202 (flag stays).
## Ruling questions
1. Archers: confirm none among raider/guard/hero, so no new bow. Or should goblin_archer (scout) get basic_bow
   (own profile; atk 11 -> 15), or should heroes include an archer hero?
2. Adventurer = role `hero` only (recommended), not role_family (hunter, cutpurse)?
3. "Plain blade": iron_sword for heroes as guards have (recommended), rusted_sword for raiders? Or rusted for both?
4. Heroes get leather_armor too, and no gold/potion (recommended)?

## Ruled by rpg-planner 2026-12-26 (plan approved)
1 No new bow (limit; archer hero later = one data row). 2 Adventurer = role hero only. 3 Rusted raiders, iron heroes. 4 Heroes leather too, no gold/potion.
Resolver reads the recipe's own field only; an unknown inventory_profile id fails at load (unit test). goblin_raider/orc_brute keep today's gold and token (raider_kit = that + sword).
Evidence: list above without SimQ anchors and without whole trees. Order: after wear gear and #1412 merge; say whether town_hero is needed.
Merge ask: heroes hit about twice as hard once dressed, raiders a little harder; owner decision 8067514804. Watch: goblin and orc kills of townspeople; wrong if raiders win clearly more raids. Design-fit: not triggered.
Put this file into the ticket's stored_artifacts when the ticket is filed.

## Deviations
- The spawner's legacy guard (`entity_spawner.py`) also had to apply the profile's items: it built recipe bodies with no inventory, so
  the resolver change alone reached only the classic compile. `founder_content.with_profile_inventory` is shared by both.
- The lookup lives in `worldassembly/recipe_inventory.py`: `resolver.py` is at its module-length ceiling.
