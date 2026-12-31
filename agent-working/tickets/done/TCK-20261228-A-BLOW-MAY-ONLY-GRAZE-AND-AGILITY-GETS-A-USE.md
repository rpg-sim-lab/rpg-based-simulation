---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE

## Title
A blow may only graze, and agility gets a use

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 100-250; layers 2

## Request Summary
Part 4d of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, M4. It changes a combat law: a blow gets a little seeded luck. The owner approved this with the design.

## Scope
1. 1 blow in 20 only grazes an average body and does a quarter of the damage; more often with agility, never above 40%.
2. Never on a sleeping, held or out-of-breath body; the list stands in the row.
3. It gives the stored, never read dodge number its reader. The unused critical-hit fields go.
4. Opening agility to placed points is a small ticket of its own after the level-up points. Quickness = 1 + p / (p + 49), p = agility above 5; at most double from everything together.
5. The leftover of the last blow counts towards the next, always less than one tick's worth; nobody saves up a second blow.
6. The rule that keeps two fighters engaged lasts at least the slowest interval in data.
7. The blow says "grazed" in the record.

## Out of Scope
Critical hits, other luck, perception and the other closed attributes.

## Acceptance Criteria
- For results by kind in the daily report, "grazed" stands on the fight mark of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- Over many blows an average body is grazed near 1 in 20 and a quick one of the same level more often.
- The same seed gives the same grazes; a different seed does not.
- No sleeping, held or out-of-breath body is ever grazed.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-RUNNING-COSTS-BREATH (goes first: out of breath)
- TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES
- TCK-20261001-SPAWN-AND-DERIVATION-HOLD-INCOMPATIBLE-DERIVED-STAT-MODELS

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md; docs/guidelines/intentional_divergences.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE/

## Related Code Areas
src/domains/combat_engagement; the damage formula; the readiness refill

## Assumptions / Open Questions
- When agility opens as a place for level-up points: today one number is both an open attribute's weight and its share of the total, so a third open attribute would raise the points a level. Separate the number of points from the weights first, or land after the points a level per kind.
All bodies start with agility 5, so in three days nobody is quick yet; the scene shows it.

## Durable state, lifecycle and clocks
The kept leftover uses the present readiness value, no new field. Seeded by its own sub-id.

## Problem
A fight has no luck at all, and agility does nothing.

## Approach
One step after the damage, before rounding; the Bible's chapter 02 changes in the same PR.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Run 1 of the plan: decisions 7 (the bar's numbers in `blow_settings`, quickness as a row with the way `quickens`), 8 (what is left over counts), 9 (`blows_by_readiness` in the action phase: only blows change places) and 10, with their unit rows. Open: decisions 1 to 6, the scene and the docs.
- The page and the export show readiness at most at the full bar.
- A cost and a bonus stay apart until the patch, so the cost is taken first: `EntityUpdate.readiness_bonus`, written by the paid-service path.
- `to_export_state` takes the full bar as an argument, because core reads no content.
- The flight comparison needs no change: it asks `attack_interval()`, which reads the data.

Run 3: decisions 1 to 5 (`graze_chance` in `src/content/blow_settings.py`, `src/engine/graze.py`, the share in `damage_from`, `grazed` on the blow, the damage event and the fight mark) with unit rows. Open: decision 6, the scene, the Bible and divergence 2.338. What the plan did not state:
- The stored base of the chance (`base_evasion`) is the data's first chance, and the derivation starts from it. A body saved before keeps its old base (a little under 0.05) until it is rebuilt from content.
- The builder takes `graze_rule`, which answers (first chance, chance).
- `last_hit_damage` keeps the full blow too, so it stays the sum of `last_hit_damages`.
- The share is an argument of `damage_from` only; `calculate_damage` has no caller in the game any more; tests still ask it for the full damage.
- The Bible still shows the old chance formula (`docs/mechanics/attribute_progression_contract.md`, `01_entity_anatomy.md`).

Run 4, done:
- [x] What the trait Quick adds is data (`trait_graze_chances` of the blow settings); unit row in `test_graze_chance.py`.
- [x] Decision 6: `accuracy`, `crit_chance`, `crit_multiplier` (schema and 11 rows), `crit_bonus` (equipment) and `crit_rate_bonus` (metadata page, frontend type and three panels) are gone; none had a reader of a value. The panels only showed a constant 0. Left: `crit_rate`, `base_crit_rate`, `crit_mult`, `crit_mod` in frontend types and panels, which the plan does not name and the backend does not send.
- [x] Scene `tests/mechanic_scenarios/test_a_quick_body_is_grazed_more_and_strikes_more.py` (not run yet).
- [x] Law text: chapters 02 and 01, the progression contract, the skill description, divergence 2.338 (2.8 points to it), parity rows COMB-318, COMB-375, PROG-127.

Limits: the older damage event path shows no grazes; `fleet_foot`'s `evasion_flat` and the weather's evasion factors are read by nothing; a save made before keeps its first chance until the body is built anew.

## Test Summary
Scene on the real kernel, default flags, 400 ticks, five seeds set far apart, counts summed. Each fighter stands against an ordinary human of equal strength.

| fighter | agility | grazing blows it took | blows it struck |
|---|---|---|---|
| goblin, quick | 15 | 28 | 210 |
| orc, ordinary | 5 | 6 | 180 |
| goblin, control | 5 | 6 | 180 |
| orc, control | 5 | 6 | 180 |

The same seed gives the same blows and grazes.

Host checks on this code:
- scenes: 1,031 passed, 3 expected failures, 1 failed: `test_defeat_deaths_are_recorded_in_unscripted_corpus_play`, a listed known red of main (here it ran into its time limit);
- integration observability, strategic, pipeline, optimization, api and worldassembly: 515 passed;
- units of the touched domains: 14,685 passed; the type check is clean.

## Files Changed
- data/content/combat/blow_settings.yaml
- data/content/entities/combat_profiles.yaml
- data/content/progression/attribute_uses.yaml
- data/content/progression/skills.yaml
- data/content/strategy/engagement_settings.yaml
- docs/core/items_and_inventory.md
- docs/engine/contracts/combat_contract.md
- docs/engine/contracts/simulation_kernel_contract.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/damage_formula_contract.md
- docs/parity_ledger/combat_movement.yaml
- docs/parity_ledger/progression.yaml
- frontend/src/components/BuildingPanel.tsx
- frontend/src/components/InspectPanel.tsx
- frontend/src/components/LootPanel.tsx
- frontend/src/test/LootPanel.metadata.test.tsx
- frontend/src/types/metadata.ts
- registries/mechanisms.yaml
- src/api/presenters/metadata_presenter.py
- src/api/presenters/state_presenter.py
- src/content/attribute_uses.py
- src/content/blow_settings.py
- src/content/schema.py
- src/content/settings_schema.py
- src/core/builder.py
- src/core/combat_constants.py
- src/core/derived_stats.py
- src/core/enums.py
- src/core/equipment.py
- src/core/export.py
- src/core/state.py
- src/core/update_models/combat.py
- src/core/updates.py
- src/domains/campaigns/survivor_rebuild.py
- src/engine/apply.py
- src/engine/behavior_consumers.py
- src/engine/blow_choice.py
- src/engine/combat.py
- src/engine/domain/action_router.py
- src/engine/domain/aoe_actions.py
- src/engine/domain/combat_actions.py
- src/engine/domain/core_actions.py
- src/engine/domain/skill_actions.py
- src/engine/economy.py
- src/engine/engagement_hold.py
- src/engine/graze.py
- src/engine/legality.py
- src/engine/patches.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/actor_validity.py
- src/engine/pipeline_phases/trust.py
- src/engine/repair.py
- src/engine/rpg_depth.py
- src/engine/scheduler.py
- src/engine/tactical.py
- src/engine/tactical_hold.py
- src/engine/wear.py
- src/entities/archetype_factory.py
- src/observability/extraction/combat.py
- src/observability/hit_events.py
- src/observability/review_record.py
- src/progression/leveling.py
- src/systems/world_systems/generator.py
- src/worldassembly/entity_spawner.py
- src/worldbuilding/compiler.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/helpers/changed_blow_data.py
- tests/helpers/graze.py
- tests/integration/optimization/test_component_patch_apply_parity.py
- tests/mechanic_scenarios/test_a_quick_body_is_grazed_more_and_strikes_more.py
- tests/mechanic_scenarios/test_a_wounded_archer_keeps_its_reach.py
- tests/mechanic_scenarios/test_readiness_and_derived_stats_value_differential.py
- tests/tools/test_entity_event_ledger.py
- tests/unit/combat/test_blow_costs_are_data.py
- tests/unit/combat/test_every_body_is_built_quick.py
- tests/unit/combat/test_graze.py
- tests/unit/combat/test_graze_chance.py
- tests/unit/combat/test_magic_attack_and_defence.py
- tests/unit/combat/test_quickness.py
- tests/unit/combat/test_readiness_regen.py
- tests/unit/combat/test_what_is_left_of_the_bar.py
- tests/unit/content/test_attribute_uses.py
- tests/unit/content/test_skills.py
- tests/unit/core/test_rpg_depth.py
- tests/unit/core/test_rpg_math.py
- tests/unit/core/test_runtime_state_contract.py
- tests/unit/engine/test_blow_order_in_one_tick.py
- tests/unit/engine/test_engagement_hold.py
- tests/unit/engine/test_free_meal_removed.py
- tests/unit/engine/test_service_admission.py
- tests/unit/progression/test_level_up_and_stat_scaling.py
- tests/unit/progression/test_species_base_stats_preserved.py

## Completion Summary
A blow may only graze: 1 in 20 against an ordinary body, one more in 100 for each point of agility above 5, never above 40 in 100, for a quarter of the damage. Never on a sleeping, frozen, stunned or out-of-breath body; the list is data. The draw is keyed, so the same seed gives the same fight. A quick body fills its bar sooner, at most twice as fast, and what is left over of one blow counts for the next. The blow's record says "grazed". The numbers of the readiness bar stand in data. The critical-hit and accuracy fields that nothing read are gone.

Known limits: placed points do not open agility yet; that follows the level-up points. No creature foresees luck, so its choices use the full damage. No shipped item adds to the chance and no shipped creature has the trait Quick. The older damage event path shows no grazes. A save made before keeps its first chance until the body is built anew.
