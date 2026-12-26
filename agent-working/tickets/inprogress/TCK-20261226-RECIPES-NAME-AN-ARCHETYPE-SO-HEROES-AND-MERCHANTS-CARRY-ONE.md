---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE
phase: inprogress
date: 2026-12-26
tags: [lifecycle]
---

# TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE

## Title
Recipes name an archetype, so heroes, travelling merchants and bandit scouts carry one

## Status
INPROGRESS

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
- Giving heroes or merchants a role or occupation they do not have on main: label-only bodies keep both as on main, and giving one would be its own later decision.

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
- `town_hero` row added (copy of `adventurer_hero`, faction town_council). The five recipes name their row with `archetype_label_only: true`.
- `PopulationRecipeSpec.archetype_id` / `.archetype_label_only` (validator: the flag needs an id); `ResolvedEntityProfile.archetype_label_only`, left out of compile_context.json when False.
- New `src/worldassembly/recipe_checks.py` (`require_recipe_content`: role, faction, species, archetype), called in the v1 recipe merge; per-individual placement moved to `spawn_position.resolve_spawn_positions`; `CompileProfileResolver.resolve` sends a label-only population to the recipe-built branch; `WorldEntitySpawner` uses the legacy guard for it.
- `resolver.py` writes one field per line and is under its ceilings because the two pieces above moved out.
- The q773 body diff's occupation and role_id change is not from this change: main's committed `compile_context.json` files hold `role_id: null` for these populations (not regenerated since `role_id=pop_spec.role` landed, #1314), while the branch side was freshly resolved. Applying a regenerated `compile_context.json` would still give spawner-built bodies that occupation; decide that before applying `regen.patch`.
- Not done: the resolved worlds and the reachability baseline are not regenerated (it needs `src` imported, and this run could not). The kit writes them as `regen.patch`; apply and commit it before review.
- What each reader of `properties.archetype_id` changes for the labelled bodies (read from source, not run):
  - `danger_reports._defend_weight`: the weight was 0.0 (no id). It is now 0.8 for `town_hero`, 0.1 for `traveling_merchant`, and stays 0.0 for `bandit_scout` (none declared), so heroes and merchants now weigh held reports (designer-ruled that heroes help; the scenario expects the merchant not to set out).
  - Birth path: a newborn's archetype comes from its species (`newborn_archetype`), not from the mother's id. The mother's id decides only the newborn's role (`declared_newborn_role`); all three rows declare CITIZEN, the same role as the no-id default, so only the recorded source changes (`NO_ARCHETYPE_DEFAULT` to `ARCHETYPE`).
  - `quests.py`: the victim's id is matched against a HUNT quest's `target_archetype_id` before the faction match. No code in `src/` and no file in `data/` writes `target_archetype_id`, so shipped quests are unaffected.
- `recipe_checks.py` is bound under `world_composition_assembly` in `registries/mechanisms.yaml` (planner-approved); `unbound_files` reads 284.
- `test_every_shipped_population_names_an_archetype` is red on `data/world_modules/populations/standard_villagers.yaml` (its `hero` and `worker` populations name none); reported to rpg-planner, not worked around.

## Test Summary
Result: no pytest run (0 passed, 0 failed, all unrun). Run here: ast.parse, lint-imports (17 kept, 0 broken), codebase.health check (exit 0; 2 new and 2 worse, all report-only duplicate blocks outside the changed files), mypy gate (exit 0).

The q773 kit run predates the latest commit; it was red on two tests in test_reproduction_profiles.py, the mechanism-registry unbound_files pin (285 against 284) and the base-red behavioral 5k. Unrun, and until `regen.patch` is applied the snapshot freshness test fails and the new scenario finds no id. Kit (written, not queued): `/mnt/data2/rpg-measure/goal-sweep/help_values/archetype_pr1_kit_v1.sh`. It regenerates, diffs the resolved fields and every body on both build paths against the base (the field diff proof), then runs the tests.

## Files Changed
- data/content/entities/entity_archetypes.yaml
- data/content/world_modules/hero_adventurers.yaml
- data/content/world_modules/trading_company_hub.yaml
- data/content/world_modules/scalable_bandit_camp.yaml
- src/worldbuilding/recipe.py
- src/worldassembly/recipe_checks.py (new), spawn_position.py, resolver.py, models.py, context.py, entity_spawner.py
- tests/unit/worldassembly/test_label_only_recipes.py (new), test_label_only_populations_may_only_shrink.py (new), test_archetype_less_bodies_take_the_population_role_as_occupation.py
- tests/mechanic_scenarios/test_a_hero_answers_an_attack_and_a_merchant_does_not.py (new)
- docs/world/assembly_contract.md
- agent-working/tickets/inprogress/TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE.md (moved from todos)
- agent-working/tickets/todos/TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED.md (rpg-planner ruling on the scouts' gear)
- agent-working/stored_artifacts/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE/plan.md (exit rule line, Deviations)

## Completion Summary
Code, data and tests for PR 1 are written: heroes, travelling merchants and bandit scouts are named on their recipes, label only, so only the archetype id reaches the body on both build paths. Not complete: regeneration, the body diff and every test are unrun.
