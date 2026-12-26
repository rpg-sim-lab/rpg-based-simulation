---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE
phase: done
date: 2026-12-26
tags: [lifecycle]
---

# TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE

## Title
Recipes name an archetype, so heroes, travelling merchants and bandit scouts carry one

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R3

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
- [x] No shipped population resolves without an archetype.
- [x] The before/after body diff covers all 51 bodies and shows only `properties.archetype_id` added.
- [x] Stats, gold, items, faction, traits and occupation of those bodies are unchanged.
- [x] A hero near a townsman under attack sets out; a merchant does not (with controls).
- [x] The test listing flagged populations fails when one is added.
- [x] The PR body states per world which heroes now answer reports.

## Related Tickets
- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE (parent)
- TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID (after this)
- TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN (after this)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED

## Related Docs
- docs/world/assembly_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE/ (written at close)
- agent-working/stored_artifacts/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE/ (plan.md "PR 1", investigation.md, test_plan.md, design_fit_reply.md)

## Related Code Areas
- src/worldassembly/, src/worldbuilding/recipe.py, data/content/entities/entity_archetypes.yaml, data/content/world_modules/

## Assumptions / Open Questions
- Design-fit on plan version 2: FIT (parent's design_fit_reply.md).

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
- The q773 body diff's occupation and role_id change came from the stale snapshots; q777, comparing fresh base against fresh head, shows only `archetype_id` on 51 bodies on both build paths.
- The branch's first commit regenerates main's stale resolved snapshots (plus report and provenance drift): `role_id` changes in 14 worlds (35 entries), and spawner-path bodies differ in 8. The label changes to the generated files are their own commit.
- State hashes move in 14 worlds, because the bodies now carry `properties.archetype_id`.
- `data/world_modules/populations/standard_villagers.yaml` names `town_hero` (label only) and `village_worker` (by its row). The may-only-shrink list reads both module directories and lists this entry as its sixth.
- What each reader of `properties.archetype_id` changes for the labelled bodies (read from source, not run):
  - `danger_reports._defend_weight`: the weight was 0.0 (no id). It is now 0.8 for `town_hero`, 0.1 for `traveling_merchant`, and is 0.3 for `bandit_scout` since #1409 declared it (0.0 before), so heroes, merchants and the 6 `dungeon_crawl` scouts now weigh held reports (designer-ruled that heroes help; the scenario expects the merchant not to set out).
  - Birth path: a newborn's archetype comes from its species (`newborn_archetype`), not from the mother's id. The mother's id decides only the newborn's role (`declared_newborn_role`); all three rows declare CITIZEN, the same role as the no-id default, so only the recorded source changes (`NO_ARCHETYPE_DEFAULT` to `ARCHETYPE`).
  - `quests.py`: the victim's id is matched against a HUNT quest's `target_archetype_id` before the faction match. No code in `src/` and no file in `data/` writes `target_archetype_id`, so shipped quests are unaffected.
- Review fixes: the freshness test compares the whole serialized `compile_context`; the spawner's breeder refusal skips a body with an archetype id, as the compiler does; the reference graph has an archetype edge for module recipes. The committed `validation_report.json` / `assembly_report.json` are not regenerated (no test reads them), so they still carry the false CAT-DEAD-001 row "Archetype 'town_hero' is active but never consumed" until each world is next resolved.
- `recipe_checks.py` is bound under `world_composition_assembly` in `registries/mechanisms.yaml` (planner-approved); `unbound_files` reads 284.

## Test Summary
Result: q783 on 10622a657: 218 passed, code health OK. q777 (full, before the last fixes): 4914 passed, 3 failures (test_behavioral_5k_regression; test_every_shipped_population_names_an_archetype; test_shipped_worlds_with_labelled_recipes_are_found); slow 66; scenarios 602 passed, 4 xfailed; architecture 406; mypy, code health and import contracts green.

The last two failures are fixed since. `test_behavioral_5k_regression` is red on main already (`tools/test_architecture/slow_known_reds.yaml`) and this change moves its numbers further. In the 5k run (urban_political, seed 42) base and head first differ at tick 62, body 23 (`town_hero`): it heard an attack on body 11 and turns from harvesting to combat_engage through `danger_reports._defend_weight`.

The review fixes, with main merged, were run by q800 on e34ce093c: 482 passed, 3 deselected; mypy, code health and import contracts green.

Spawner-path tests after the snapshot regeneration, all green: integration `campaigns/test_survivor_identity_reconstruction`, `certification/test_catalog_arena_smoke`, `certification/test_catalog_vs_legacy_scenario_semantics`, `domains/adventure/test_adventure_decision_pipeline_phase`, `worldassembly/test_world_entity_spawner`; unit `certification/test_catalog_scenario_state_builder`, `cognition/test_common_knowledge`, `content/test_reproduction_profiles`, `core/test_occupation_field`, `worldassembly/test_archetype_less_bodies_take_the_population_role_as_occupation`, `worldassembly/test_entity_spawner_legacy_guard`, `worldassembly/test_label_only_recipes`, `world/test_perc02a_senses_signals_night`.

## Files Changed
- data/worlds/*/resolved/ (regenerated)
- data/world_modules/populations/standard_villagers.yaml
- registries/mechanisms.yaml
- tests/integration/worldassembly/test_resolved_snapshot_freshness.py, tests/unit/content/test_reproduction_profiles.py
- data/content/entities/entity_archetypes.yaml
- data/content/world_modules/hero_adventurers.yaml
- data/content/world_modules/trading_company_hub.yaml
- data/content/world_modules/scalable_bandit_camp.yaml
- src/worldbuilding/recipe.py
- src/content/reference_graph.py
- tests/unit/content/test_reference_graph.py
- agent-working/tickets/inprogress/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE.md
- src/worldassembly/recipe_checks.py (new), spawn_position.py, resolver.py, models.py, context.py, entity_spawner.py
- tests/unit/worldassembly/test_label_only_recipes.py (new), test_label_only_populations_may_only_shrink.py (new), test_archetype_less_bodies_take_the_population_role_as_occupation.py
- tests/mechanic_scenarios/test_a_hero_answers_an_attack_and_a_merchant_does_not.py (new)
- docs/world/assembly_contract.md
- agent-working/tickets/done/TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE.md (moved from todos)
- agent-working/tickets/todos/TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED.md (rpg-planner ruling on the scouts' gear)
- agent-working/stored_artifacts/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE/plan.md (exit rule line, Deviations)
- agent-working/stored_artifacts/TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE/plan.md, investigation.md, test_plan.md (new, written at close)

## Completion Summary
The hero, travelling merchant and bandit scout recipes name an archetype as a label only, so 51 bodies carry an archetype id and are otherwise unchanged on both build paths. Heroes now answer calls for help, merchants weigh reports, and bandit scouts answer at 0.3 (declared by #1409). The resolved worlds are regenerated, including main's snapshots that had been stale since #1314.
