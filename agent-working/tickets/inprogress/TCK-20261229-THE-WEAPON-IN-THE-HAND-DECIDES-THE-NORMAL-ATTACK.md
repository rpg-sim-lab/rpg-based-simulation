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
- For every archetype, with its weapon and without: same reach, damage, time between blows and chosen weapon as before. State hashes of two daily worlds equal after one day.
- In a test catalog, on the real kernel: a body whose special attack is for the staff casts with it, and one whose special attack is for sword and axe uses it with both; each gives the basic blow with any other weapon. Control: without a special attack only basic blows.
- A mage whose special attack is the bolt does not swap his staff for a sword.
- A weapon without a type, a type without exactly one basic row, an unknown attack, a strength or pace of 0 stop the load and name the row.
- A checkpoint written before the change loads, its bodies with the right reach.
- The PR body has the SimQ coverage line.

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
No new field on a body. The attack is looked up from the archetype id a body already keeps and the weapon in its hand. Reach, base reach and readiness speed are saved derived numbers; they are worked out from the row when a body is made, when it is restored, and when its stats or its weapon change.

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

**Own magic of a body (not done in this run):** the next run takes it. Today's base 8 is used in `src/engine/blow_numbers.py::attack_of`, and this run's ruling forbids editing `src/engine`; rpg-planner has to say which holds.

## Test Summary

## Files Changed

## Completion Summary
