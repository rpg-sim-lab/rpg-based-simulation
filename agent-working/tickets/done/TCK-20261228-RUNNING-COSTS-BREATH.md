---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-RUNNING-COSTS-BREATH
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-RUNNING-COSTS-BREATH

## Title
Running is faster and costs breath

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
files 14; src 100-250; layers 3

## Request Summary
Part 4c of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, M3, rule 3. Owner: "Running should be evaluated for both pursuit and retreat."

## Scope
1. Walking costs what a body wins back. Running takes a fifth less time and costs 6 stamina a tile.
2. Below 10 stamina a body is out of breath: slow and without skills, until it is back at 30.
3. Today's 30% weaker blows of a tired body go in the SAME change, or tiredness is punished twice.
4. One exception by data: the wolf's trot costs no breath and is no faster.
5. Endurance opens to level-up points; stamina is 100 + 5 per endurance above 5.
6. When to run is weighed by the brain, in a chase and in a flight.
7. Out of breath is an event.

## Out of Scope
Charge, guard, bows.

## Acceptance Criteria
- For results by kind in the daily report, "out of breath" stands on the body row or the fight mark of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- PURSUIT: a hunter runs after its quarry; one of them runs out of breath and the chase ends.
- RETREAT: a hurt body runs from its enemy; one of them runs out of breath.
- The numbers of both stand apart in the PR body: tiles, stamina, who ran out, how it ended; with a control that only walks.
- The small plant eater gets away at first and is caught when out of breath.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (goes first)
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-RUNNING-COSTS-BREATH/

## Related Code Areas
the walking clock of 4b; the stamina rules; src/engine/decision

## Assumptions / Open Questions
Between 4b and 4c a fast archer can back away without tiring; this ends it.

## Durable state, lifecycle and clocks
Out of breath has a start and an end line (10 and 30), so it needs a typed state or a derivation that remembers which side it came from: decide at the plan. Stamina must be in the state digest.

## Problem
Chases never end by tiredness, and a tired body only hits weaker.

## Approach
Use the clock of 4b with one factor; no second movement path.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Run 1 (state, penalty, largest stamina) is in. Two choices the plan did not state:
- A body being made is given its largest stamina from its own endurance, through a rule handed to the builder: the world builders may not import `progression` (layer contract), and neither a spawn table's classes nor a newborn give a class or breakthrough bonus. A recompute and a rebuilt survivor count both.
- Body states gained `is_out_of_breath` (a held state entered by stamina) beside `skills_barred`, for the vitals report.

Run 2 (gait, haste, the choice at each tile) is in. Choices the plan did not state:
- The old mode factors (1.2, 1.5, 0.5) were already gone with the walking clock; nothing was removed.
- The re-emission of a held move carries the stored haste, so a chase keeps it when the tracked position moves.
- "Moved lately" is the walking test over the window the danger reading uses for "closing".

Run 3 (review record, scenes, docs). Choices the plan did not state:
- The review record's `body` row is written once, when a body is first seen, so it cannot hold counts. `out_of_breath` is a per-body field of the key and tick rows instead: how often is the number of times it turns true, how long the ticks it stays true. The daily report does not sum it yet.
- The scenes build their bodies by hand. The hunter is hungry and has also chosen the fight, and each fleeing or hunted body has just been struck. The control patches the one function that says a body may run.

Decision 10 of the plan, settled at the design check of the finished code: the work queue keeps its own line of 20 stamina points, and the self estimate its share of 0.2. The queue's line decides who thinks first in a full tick, before a body is out of breath, so it does not mean the same thing. No reader of its own was found in the attribution code.

## Test Summary
Scenes on the real kernel, default flags, midday, open ground, 200 ticks. Seeds 42 and 7 gave the same numbers. "Control" is the same scene with nobody able to run.

| scene | who | tiles walked | tiles run | lowest stamina | out of breath at tick | first hurt at tick | end |
|---|---|---|---|---|---|---|---|
| hunt, running | wolf (hunter) | 143 | 0 | 94 | never | never | keeps on its quarry |
| hunt, running | small plant eater | 77 | 65 | 6 | 23 | 28 | caught only after its breath is gone |
| hunt, control | wolf (hunter) | 151 | 0 | 94 | never | never | keeps on its quarry |
| hunt, control | small plant eater | 150 | 0 | 99 | never | 8 | caught 20 ticks sooner |
| flight, running | orc (chaser) | 6 | 23 | 15 | never | never | stops running and gives up |
| flight, running | hurt goblin | 9 | 29 | 8 | 39 | 28 | gets away, 12 tiles off, 58 health left |
| flight, control | orc (chaser) | 57 | 0 | 95 | never | 81 | kills the goblin |
| flight, control | hurt goblin | 49 | 0 | 95 | never | 38 | dies |

A wolf after a hurt person runs no tile and is never out of breath; the person ran 27 tiles and got 14 tiles away.

Host checks on the code of the last code commit:
- scenes: 1,028 passed, 3 expected failures, 1 failed: `test_defeat_deaths_are_recorded_in_unscripted_corpus_play`, a listed known red of main (here it ran into its time limit);
- integration observability, strategic and pipeline: 290 passed;
- unit engine, perf, movement and tools: 6,486 passed; the 8 failures were the first form of the state hash tests, written for a version 8 that turned out not to be needed, and pass in their final form;
- one run over all units of the touched domains, all scenes and the integration tests reached 97 % within its time limit with that one failure only.

## Files Changed
- data/content/combat/body_states.yaml
- data/content/living/species.yaml
- data/content/movement/walking_settings.yaml
- data/content/progression/progression_settings.yaml
- docs/core/attributes_and_classes.md
- docs/core/entities.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/damage_formula_contract.md
- docs/observability/review_record.md
- docs/parity_ledger/combat_movement.yaml
- docs/performance/wall_clock_inventory.json
- docs/performance/wall_clock_inventory.md
- docs/simulation_quality/quality_scoring_contract.md
- docs/world_rules/scenarios/space-environment-batch-04.md
- docs/world_rules/space-environment/movement-navigation.md
- src/content/body_states.py
- src/content/progression_settings.py
- src/content/schema.py
- src/content/settings_schema.py
- src/content/walking_settings.py
- src/core/builder.py
- src/core/movement_modes.py
- src/core/navigation_component.py
- src/core/navigation_purpose.py
- src/core/state.py
- src/core/updates.py
- src/domains/campaigns/survivor_rebuild.py
- src/engine/apply.py
- src/engine/blow_choice.py
- src/engine/body_states.py
- src/engine/checkpoint_fields.py
- src/engine/checkpoint_schema.py
- src/engine/combat.py
- src/engine/domain/skill_actions.py
- src/engine/legality.py
- src/engine/lodging.py
- src/engine/movement.py
- src/engine/patches.py
- src/engine/pipeline_phases/actor_validity.py
- src/engine/pipeline_phases/movement.py
- src/engine/rpg_depth.py
- src/engine/tactical.py
- src/engine/tactical_approach.py
- src/engine/walking_clock.py
- src/entities/archetype_factory.py
- src/observability/extraction/vitals.py
- src/observability/hit_events.py
- src/observability/review_record_rows.py
- src/progression/leveling.py
- src/strategy/destination_suppression.py
- src/systems/strategic_systems/intelligence.py
- src/systems/world_systems/generator.py
- src/worldassembly/entity_spawner.py
- src/worldbuilding/compiler.py
- tests/architecture/state_digest_allowlist.yaml
- tests/architecture/tuning_literal_allowlist.yaml
- tests/fixtures/event_extractor_characterization/unit_corpus.jsonl
- tests/helpers/chase.py
- tests/integration/observability/test_a_dead_body_is_not_a_perceived_threat_through_the_real_kernel.py
- tests/mechanic_scenarios/test_a_badly_hurt_quarry_is_run_down.py
- tests/mechanic_scenarios/test_a_chase_after_a_small_plant_eater_ends_when_it_is_out_of_breath.py
- tests/mechanic_scenarios/test_a_hurt_body_that_flees_runs_until_it_is_out_of_breath.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/unit/content/test_body_states.py
- tests/unit/core/test_rpg_depth.py
- tests/unit/core/test_rpg_math.py
- tests/unit/engine/test_body_states.py
- tests/unit/engine/test_checkpoint_fields.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_checkpoint_schema.py
- tests/unit/engine/test_out_of_breath.py
- tests/unit/engine/test_proof_digest_contract.py
- tests/unit/engine/test_walking_clock.py
- tests/unit/movement/test_choose_gait.py
- tests/unit/movement/test_haste_life.py
- tests/unit/movement/test_movement_wait_and_anti_oscillation.py
- tests/unit/observability/test_review_record.py
- tests/unit/progression/test_largest_stamina.py
- tests/unit/progression/test_progression_settings_in_data.py
- tests/unit/strategic/test_a_walk_for_materials_drops_the_haste_of_a_flight.py

## Completion Summary
Creatures can run. A run tile takes a fifth less time and costs 6 stamina, a walked one costs 1, and the choice is weighed at every tile of a chase or a flight. Out of breath is one more row of the body states: slow, no running, no skills, from below 10 until 30. The 30 % weaker blow of a tired body is gone in the same change. Largest stamina grows with endurance. The wolf's trot is as fast as a run and costs no breath. The haste of a walk is part of the state hash while it is not 0; no older hash moves, so the scheme stays version 7.

Known limits: two equally fast runners keep their distance until one is tired; keeping away, kiting and the walk to prey before a strike has won are walked; the daily report does not add up "out of breath" yet. Some older descriptive texts still name the old stamina prices (stamina rows of the parity ledger, the movement overhaul specification, the cost page).

Not done here: scope 5's opening of endurance to level-up points. It follows the level-up points themselves (#1480, on hold by #1093 8170315719) as its own step together with agility.
