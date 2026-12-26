---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
phase: inprogress
date: 2026-11-26
tags: [lifecycle]
---

# TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE

## Title
The legacy guard spawn path gives its bodies no archetype, so their newborns take the CITIZEN default instead of a declaration.

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-26, DEFERRED until after M1 (owner #715 7187036170). rpg-designer classed it SKIPPABLE: P3, not M1-blocking.

Facts (inspected, rpg-implementer-3 and rpg-planner on births-2):
- 35 shipped PopulationSpec entries have no archetype_id (e.g. pop_0/1/2 hero/scout in crowded_frontier and dungeon_crawl, trading_pop_0 merchant).
- They spawn through _spawn_legacy_guard (src/worldassembly/entity_spawner.py:119), which bypasses build_entity's archetype_id stamp (archetype_factory.py:79).
- Births gives their newborns the declared NO_ARCHETYPE_DEFAULT (CITIZEN), and the births spy reports them as legacy_no_archetype.
- The loader refuses a legacy entry that spawns MONSTER for a breeding species, so the default is safe today.

## Scope
Every body gets an archetype id, in three PRs (rpg-planner; designer ruling 2026-12-26). For a recipe-built body it is a label and a help value only.
- PR 1: recipes name an archetype (heroes `town_hero`, merchants `traveling_merchant`, the 6 dungeon_crawl bandit scouts `bandit_scout`); stats, gear, gold, faction, traits and drives unchanged.
- PR 2: live spawn paths (`spawn_*`, boss, territory, calamity) stamp the id.
- PR 3: a body built without an archetype is refused, including the no-context compile (last, after its tests move); the legacy guard is removed, or renamed to the recipe builder if the label-only flag wins.

## Out of Scope
- Changing newborn_role values.
- Merchants' starting goods and coin: TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN.
- Weapons and armour: TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED.
- Typed identity fields: TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS.
- Spawn stat models: TCK-20261001-SPAWN-AND-DERIVATION-HOLD-INCOMPATIBLE-DERIVED-STAT-MODELS.

## Acceptance Criteria
- No shipped population spawns without an archetype; legacy_no_archetype = 0 in the births spy.
- No living body lacks an archetype at start, after births, and after lair, boss and territory spawns.
- Stats, gold, items, faction and traits of every recipe-built body are the same before and after PR 1.
- A hero near a townsman under attack sets out; a merchant does not (with controls).
- A body with no parent archetype and no kind default is refused with the kind named.

## Related Tickets
- TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE (child, PR 1)
- TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID (child, PR 2); this ticket closes with PR 3
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN (after PR 1; filed on rpg-planner's branch)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED
- TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS (follows)
- overlap scan: search_docs run 2026-11-26, no duplicate.

## Related Docs
- drafts/rpg-designer-newborn-role-combined-ruling.md (32e87cec) point 4

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE/ (plan.md, investigation.md, test_plan.md)

## Related Code Areas
- src/worldassembly/entity_spawner.py (_spawn_legacy_guard), src/worldassembly/resolver.py, data/worlds/*/world.yaml

## Assumptions / Open Questions
- Label-only flag for PR 1 (plan.md); the design-fit rerun is open.
- New rows needed: `town_hero`; world boss and calamity creature (PR 2).

## Durable state, lifecycle and clocks
Key: the population id. Full table in plan.md, "Durable fields: key and lifecycle".
- `PopulationRecipeSpec.archetype_id` and `.archetype_label_only`: set in world module yaml, fixed at module load.
- `ResolvedEntityProfile.archetype_label_only`: set from the recipe at resolve (written to compile_context.json when True), read at spawn.
- The flag leaves a population when its row describes the body truly on both build paths; the fields go with the last one (plan.md, exit rule).

## Implementation Notes
- Planned (plan.md); no code yet.
- PR 3 is paused. rpg-planner's rulings for it: the only exempt list is `NON_LIVING_KIND_ALLOWLIST`; the lair occupant and the territory mob get archetype, need and drive ids.
- rpg-planner for PR 3 also: the slot table has `lair_occupant` and `spawned_hero`.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
