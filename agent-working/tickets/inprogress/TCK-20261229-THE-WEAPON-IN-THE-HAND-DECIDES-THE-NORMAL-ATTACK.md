---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK

## Title
The type of the weapon in the hand decides the normal attack: a basic one for everybody, one special one for each class or kind

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 15; src 150-250; layers 3

## Request Summary
Owner, #1093 8190377175: "normal attack is change based on currently equipped weapon type", with "two type of normal attack, basic one everyone now, all physical attack, the other type is special from the class, a bit stronger or different". A body has one special attack only, learned by itself with its class or a breakthrough (8190560943, 8190733119). This ticket builds the rule with today's numbers, so nothing in the game changes. The special attacks come right after, in TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC and TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK.

## Scope
1. The unread `combat_profile` rows become the normal attacks: weapon type, basic or special, sort, reach, strength, pace. Their unread fields for accuracy and critical hits go.
2. Every weapon has a type. One function answers what a body's normal attack is with the weapon in its hand. Which special attack a body has, at most one, is named in a data row, never by a class name in code. It works with every weapon type its row lists.
3. Reach has one source, these rows and the weapon; `attack_range` in the stat profiles goes.
4. The gear choice counts what the normal attack with a weapon would do, and its reach.

## Out of Scope
Any special attack in the shipped data. Learning one from a teacher. The gear part's values per weapon type (G2).

## Acceptance Criteria
- For every archetype, with its weapon and without: same reach, damage, time between blows and chosen weapon as before. State hashes of two daily worlds equal after one day. *Open: the first sentence holds (`unit/content/test_normal_attack_table.py`); the hashes are not measured, and a swing's record now names its row, so a hash taken during an ordinary swing differs by that id.*
- In a test catalog, on the real kernel: a body whose special attack is for the staff casts with it, and one whose special attack is for sword and axe uses it with both; each gives the basic blow with any other weapon. Control: without a special attack only basic blows. *Test: `mechanic_scenarios/test_the_weapon_in_the_hand_decides_the_normal_attack_through_kernel.py` (not yet run).*
- A mage whose special attack is the bolt does not swap his staff for a sword. *Holds for a bolt of strength 3 (`test_a_mage_whose_special_attack_is_the_bolt_keeps_its_staff` in `unit/content/test_normal_attack_gear_choice.py`); a bolt of strength 1 is not run.*
- A weapon without a type, a type without exactly one basic row, an unknown attack, a strength or pace of 0 stop the load and name the row. *Holds: `unit/content/test_normal_attack_rows.py`.*
- A checkpoint written before the change loads, its bodies with the right reach. *Holds: `unit/content/test_normal_attack_table.py`.*
- The PR body has the SimQ coverage line. *Open: written with the PR.*

## Related Tickets
- TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC (next)
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
data/content/entities/ (combat and stat profiles, archetypes); data/content/world/items.yaml; src/content/schema.py; src/engine/blow_numbers.py; src/engine/combat.py; src/progression/leveling.py; src/core/items.py; src/core/equipment.py

## Assumptions / Open Questions
- None open.

## Durable state, lifecycle and clocks
No new field on a body. The attack is looked up from the archetype id a body already keeps and the weapon in its hand. Reach, base reach and readiness speed are saved derived numbers; they are worked out from the row when a body is made, when it is restored from a save without an own reach, and when its stats or its weapon change.

## Problem
Every ordinary blow is the same physical blow; the attack names in the data ("arcane bolt", "crushing blow") are read by nothing, so no kind or class can strike in its own way.

## Approach
Give the unread rows a meaning instead of adding a second family. One function, asked by the blow, the reach, the speed and the gear choice.

## Revert Path
Revert the pull request. Nothing stored changes.

## Implementation Notes

**Step 1 (table from today's code):** `tests/unit/content/test_normal_attack_table.py` with its expected text `normal_attack_table.txt`, committed before any data change; later steps leave it unchanged. It shows that today's gear choice swaps a mage's staff for the ember axe, which step 4 has to reckon with.

**Step 2 (rows and load refusals):** `combat_profiles.yaml` became `normal_attacks.yaml` plus `weapon_types.yaml`; the archetype field is `special_attack` (may be empty); every weapon item names its `weapon_type`. The refusals are in `src/content/normal_attack_checks.py`, tested in `test_normal_attack_rows.py`. No `accuracy`, `crit_chance` or `crit_multiplier` existed on the old rows, so there was nothing to remove. A population without `archetype_id` and a role reach above 1 is refused; no shipped world has such a population. Only the load and the table read the rows so far.

**Stored older form:** only the resolved worlds' `compile_context.json` files hold `combat_profile_id`; no entity or checkpoint does. The old files still load, because the extra key is ignored.

**Own magic of a body (run 2):** every stat profile carries `own_magic` (8.0, required, 0 or more). `first_magic_attack(archetype_id)` in `src/content/blow_settings.py` answers it from the profile the archetype names, else the blow settings' number, and `attack_of` asks it (rpg-planner allowed that one function under `src/engine`). Nothing is stored on a body. A missing or negative value stops the load with file and row (`OwnMagicError`).

**Mended after run 1's wide check (run 2):** a refused row's schema error now starts with the row's id, for every family. The test population of role guard in `test_assembly.py` names `frontier_guard`, as the shipped worlds do, because a role reach of 2 without an archetype is refused. The unbound-files pin is 299: `normal_attack_checks.py` is a load helper with no mechanism.

**To settle in step 4:** today's gear choice takes the ember axe over a mage's staff.

**Step 3, reach and speed (run 3):** `normal_attack_of` and `attack_numbers(archetype_id, equipment, own_range)` are in `src/content/blow_settings.py`. Places that pass or set a range:
- Makers of bodies (the row decides for a known archetype, through `attack_rule` of `spawn_combat_stats_are_final`): `archetype_factory` (spawn and newborn), `entity_spawner`, `worldbuilding/compiler`, `systems/world_systems/generator` (four).
- Restore: the `base_range` field rule in `checkpoint_fields`.
- Survivor rebuild and stat recompute: `survivor_rebuild`, `apply` through `get_effective_stats` and `recalculate_combat_stats`.
- Still hand over a number that the row now overrides or that a body without archetype keeps: `stat_profiles.yaml` `attack_range`, `schema`, `contract_builder`, `runtime_contract`, `worldassembly/{resolver, models}`, `content_semantics/defaults`, the compiler's default 1.

Speed: `readiness_gain(attributes, pace)`; the engagement hold reckons with the largest pace. The table's one changed line is the carried goblin archer (3 back, bare and armed).

**`attack_range`** stays in the stat profiles (rpg-planner, run 4): the reach of a body that names no archetype.

**Blow (run 4):** `ordinary_blow(entity, row_id)` in `engine/blow_numbers.py` gives id, sort and attack x strength; the immediate blow, the landed swing and the blow choice ask it, and one resolution in `combat.py` serves it and skill blows. An ordinary swing's record now names its row in `what`; `skill_of_record` (`content/skills.py`) tells the three readers whether it is a skill. Hashes of a state holding an ordinary swing move by that id only. `swing_spread` also takes the swing at the quickest pace; with every pace 1 it is unchanged. Area blows still strike with the physical attack.

**Gear choice (run 4):** `weapon_terms` (`engine/blow_numbers.py`) gives a weapon's worth and reach from the row; `core/equipment.py` gets it through `WearRule`. `should_replace` and `auto_equip` (no caller in `src`) still weigh the item alone. A mage takes the ember axe because its Attack beats the staff's by more than the 12 it loses for reach (`wear_reach_loss` 6 x 2 tiles).

**Records (run 5):** `FightBlow.normal_attack_id` carries the row a landed ordinary blow was struck by, taken from the swing. `struck_with` (`observability/tick_facts.py`) gives both records `normal_attacks` and `skills`, so the cause record's attack row now names skills too. Readers take the rows' keys by name (the daily report in `tools/test_architecture` among them).

**Docs (run 5):** chapters 01 and 02, the two record pages, divergence 2.364. Chapter 02's sentence on which blows are physical changed with it.

**Limits:** area blows strike with the plain physical attack and name no row. `should_replace` and `auto_equip` have no caller in `src` and weigh the item alone.

## Test Summary

So far (the ticket stays in progress). Run 1's queued check q1462: 6676 passed, 5 failed (mended in run 2), mypy clean, the table of ordinary blows green. Run 2: ruff clean on the new test, code health 0 new and 0 worse, import contracts 17 kept. Queued check q1466 on ba8ca59fcf (the unit, integration, scene and architecture folders, mypy on the changed `src` files): result not yet known.

Run 3: q1498 on 9c1aa35c09: 9521 passed, 5 failed, 1 mypy line; q1499 (scenes): 114 passed, 7 failed. Mended after: the mypy line, my new broken-weapon test, the `species` key in `test_assembly`, the magic-number test (a body of an archetype takes its profile's `own_magic`), the old-rule control of the wounded archer. Queued: q1514 on 21a081e584 (the mends) and q1515 on a1c28763c3 (the base, to tell which reds were there before: `test_lifecycle` near-death, `test_rpg_advancement` XP with full inventory, the swing file's two wolf rows, the goblin archer's own-reach shot).

Run 4: q1514 on 21a081e584: 145 passed, 6 failed, mypy clean. q1517 on d3dc23e51e (unit folders, `tests/integration/content`, architecture): 10597 passed, 7 failed, mypy clean on the changed `src` files. q1518 on d3dc23e51e (17 scene files): 144 passed, 5 failed. The table of ordinary blows and of the weapon choice is unchanged. Reds left:
- Known, from the swing branch: near-death hardening, XP with a full bag, the two wolf rows of the swing scene, the goblin archer's own-reach shot.
- Mine, mended after q1517 and not run since: `test_assembly` profile preservation (the archetype added in run 2 replaced the profile override).
- Not in the known list, not run on the base: `test_combat_reward_via_intent` (the attack only starts a swing); the hunting grid's two wolf rows and the shopkeeper orc (they order a skill where the test expects `ATTACK`); the two fireball rows of the magic scene (a cast is told apart by its cooldown rising on the tick of the hit).

Last checks, on e20b79500a: q1534 (units) 10211 passed, mypy clean; q1535 (scenes) 149 passed, 3 failed, all in the weapon scene (the shipped attack row where the scene's test row was expected). Mended in 5fd8edc2f4: the scene holds the catalog its rows are added to, because a kernel installs a fresh one. Not run since.

Acceptance, the two open points: the state hashes of two daily worlds are not measured; the PR body's SimQ coverage line is written with the PR.

## Files Changed

Run 5 adds: `core/update_models/combat.py`, `engine/combat.py`, `observability/{tick_facts, review_record, cause_record}.py`; docs `mechanics/{01_entity_anatomy, 02_combat_laws}.md`, `observability/{cause_record, review_record}.md`, `guidelines/intentional_divergences.md`; tests `mechanic_scenarios/test_the_weapon_in_the_hand_decides_the_normal_attack_through_kernel.py`, `unit/combat/test_ordinary_blow_row.py`, `unit/observability/test_cause_record.py`.

Run 4 adds: `content/{blow_settings, schema, skills}.py`, `core/equipment.py`, `engine/{blow_choice, blow_numbers, combat, engagement_hold, gear_offer, swing, wear}.py`, `engine/domain/combat_actions.py`, `engine/pipeline_phases/actions.py`, `observability/shapers/combat.py`; tests `unit/combat/test_ordinary_blow_row.py`, `unit/content/test_normal_attack_gear_choice.py`.

So far, resolved worlds aside (`data/worlds/*/resolved/`, made again with the world resolve command):
- data: `combat/blow_settings.yaml`, `entities/{combat_profiles (removed), normal_attacks, weapon_types, entity_archetypes, stat_profiles}.yaml`, `world/items.yaml`, `progression/skills.yaml`
- src: `content/{blow_settings, matrix, normal_attack_checks, profile_lookups, reference_graph, repository, resolver, schema, validator}.py`, `engine/blow_numbers.py`, `worldassembly/{models, resolver}.py`
- tests: `unit/content/{test_normal_attack_table, test_normal_attack_rows, test_layered_catalog, test_resolvers}.py` and `normal_attack_table.txt`, `unit/combat/test_own_magic.py`, `unit/core/{test_registry_bridge, test_catalog_fallback}.py`, `unit/worldassembly/{test_assembly, test_archetype_preservation}.py`, `unit/tools/test_mechanism_registry_completeness_check.py`
- docs: `mechanics/{01_entity_anatomy, attribute_progression_contract, content_usage_matrix}.md`
- tools: `generate_content_inventory.py`

## Completion Summary
