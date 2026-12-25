---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE
phase: open
date: 2026-12-26
tags: [lifecycle]
---

# TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE

## Title
Recipes name an archetype, so heroes, travelling merchants and bandit scouts carry one

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R2

## Estimate
files 40; src M; layers 2

## Request Summary
PR 1 of TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE. 51 bodies in the shipped worlds have no archetype: 30 heroes in 10 worlds, 15 merchants in 4, 6 bandit scouts in 1 (15 heroes and 15 merchants are in the daily-run worlds).

## Scope
- New row `town_hero`; the five recipes name `town_hero`, `traveling_merchant` or `bandit_scout` with `archetype_label_only: true`.
- Label-only resolution on the classic compile and the spawner path.
- Regenerated resolved worlds, the may-only-shrink list test, scenarios with controls.

## Out of Scope
- Live spawn paths: TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID.
- Merchants' goods and coin: TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN.
- Weapons and armour: TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED.
- Stat models: TCK-20261001-SPAWN-AND-DERIVATION-HOLD-INCOMPATIBLE-DERIVED-STAT-MODELS.
- Refusing a body without an archetype (parent ticket, PR 3).

## Acceptance Criteria
- No shipped population resolves without an archetype.
- The before/after body diff covers all 51 bodies and shows only `properties.archetype_id` added.
- Stats, gold, items, faction, traits and occupation of those bodies are unchanged.
- A hero near a townsman under attack sets out; a merchant does not (with controls).
- The test listing flagged populations fails when one is added.
- The PR body states per world which heroes now answer reports.

## Related Tickets
- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE (parent)
- TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID (after this)
- TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN (after this)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED

## Related Docs
- docs/world/assembly_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE/ (plan.md "PR 1", investigation.md, test_plan.md, design_fit_reply.md)

## Related Code Areas
- src/worldassembly/, src/worldbuilding/recipe.py, data/content/entities/entity_archetypes.yaml, data/content/world_modules/

## Assumptions / Open Questions
- The design-fit rerun on plan version 2 is needed before code.

## Durable state, lifecycle and clocks
Key: population id. `PopulationRecipeSpec.archetype_id` and `.archetype_label_only` from module yaml; `ResolvedEntityProfile.archetype_label_only` set at resolve, read at spawn. Removal: plan.md exit rule.

## Problem
Heroes, merchants and scouts have no archetype, so readers that look one up find nothing.

## Approach
Name the row on the recipe and flag it label only, so the body is still built from the recipe.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
