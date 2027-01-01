---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING

## Title
One record of what a body is doing, and one data row per action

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
files 45; src 400-800; layers 4

## Request Summary
A body at work has one small record: what it does, with what, since when, until when. One data row per action holds its length and rules, and the effect comes at the end. Harvest, picking up, looting and paid work move onto it. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. Rows, their check at load, the record, its typed update, saving, and the one question "is this body busy, and until when".
2. Harvest: one place that stops, ends and starts actions, after walks and blows; who acts and who walks ask the record.
3. Picking up and looting by request; the old harvest part is removed.
4. Paid work, pay for the part done, and who comes first at one tree.
5. What wakes a busy body (one line of data per event), the head start of going on, the scenes and the documents.

## Out of Scope
Eating, gear, potions, trade, quests, lessons, craft, repair, stamina for work: a small PR per group afterwards. Any use of "others can see that a body is busy".

## Acceptance Criteria
- The proofs named in the plan ("Proof of the first change") hold in the real kernel, two kinds or more, each with a control.
- The owner's condition: every field of a row changed in data only, and one row added with an existing sort, are followed by the game with no code change.
- The saved form changes once, with the next free number, and nothing else changes it in this PR; an old save in the middle of a harvest or shift loads with an idle body.
- No second answer to "busy" is left: the seven places that read the task today ask the record.
- The event of a stopped action is recorded; the PR body has the Watch / Wrong if, SimQ coverage and design-fit lines.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
- TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR (first: the rule for removed saved fields)
- TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE (first)
- TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE (its walk-over looting ends here; the goal to loot stays there)
- TCK-20261123-A-SECOND-WORKER-STARTS-A-MAINTENANCE-SHIFT-ANOTHER-ALREADY-HOLDS-AND-LOSES-IT-UNPAID

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/03_economic_laws.md; docs/mechanics/04_strategic_cognition.md; docs/engine/authoritative_pipeline.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING/

## Related Code Areas
src/engine/pipeline_phases/; src/core/; src/content/; src/engine/legality.py

## Assumptions / Open Questions
Until the loot ticket is built a body picks up only by the request step 3 makes; the plan's wording rules.

Which text is final: `plan.md`, sha256 c2ea9815c5cf. It is draft 3074b645 with the owner's two answers in section 8. The owner's comments name 361b4a24, the draft minutes before; after it one point changed: a hit in the last tick of a shift, if large enough to stop the action, pays the part done (5 of 6 coins) instead of nothing. The two choices he answered read the same in both.

## Durable state, lifecycle and clocks
The record on the body: written when an action starts, cleared when it ends or stops, saved and part of the state hash. Its clock is the last working tick, fixed at the start.

## Problem
Being busy is told in seven places by the task, paid work hides its start in the task, looting has no task, and most actions take no time at all.

## Approach
The plan, in five worker steps on one branch, one PR.

## Revert Path
Revert the PR.

## Implementation Notes
Step 1 (rows and record) is built; nothing starts an action yet.
- Rows: `data/content/actions/action_rows.yaml` (`harvest_heavy` with strength, `harvest_light`, `pick_up`, `loot`, `paid_shift`) and the shared values in `action_settings.yaml` (1 % a point, 25 % at most, head start 15 as in `decision_settings.yaml`). Which resource names which harvest row is step 2.
- Picking up and looting take **10 ticks** in the rows, not the 5 and 15 of the run ruling: the ruling gave those for the case that the code has no number, and it has one (10, `interaction.py`). Open for rpg-planner.
- Only the sorts `take` and `work` load; the others come with their groups.
- Record `src/core/action_record.py`, question `src/core/busy.py`, writer `src/engine/action_apply.apply_action_update`. Saved form stays 7; the old-save row is `FieldRule("action", ...)`.

Step 2: gathering from a resource node runs on the record. Picking up, looting and paid work are unchanged.
- One place for stop, end, start: `src/engine/pipeline_phases/body_actions.py`, run inside the existing `interaction_routing` slot (no new phase, so no new clock reading).
- Every resource row names its `harvest_action` (heavy: wood, iron, stone, crystal, silver, ember core, frost shard; light: the rest); a node kind without a row uses `default_harvest_action`. `counted_from` moved into the settings file.
- Any task written for a body at work counts as its own other choice; a stunned, frozen or collapsing body stops as COLLAPSED; a long-term plan asks a stop through the task.
- A one-tick action ends in the tick it starts. Starting neither needs nor empties the readiness bar.
- Removed with no caller: `HarvestSystem` (both files) and `HarvestAction`, with `test_harvest_channeling.py`; `test_resource_conservation_v2.py` called only the removed path (full bag stays covered by `test_resource_conservation.py` and `test_body_actions.py`).
- New event `action_stopped`, listed as unscored.
- Still naming the removed code, not this role's or not this step's: tuning literal baseline and allow list rows under `tests/architecture/` (testing-planner), one line in `docs/parity_ledger/town_resource.yaml` (milestone).
- 2026-12-31 (rpg-planner): `test_the_next_item_needs_a_new_request` measured the gap from a request the scene gave by hand to a body with no plan of its own; with the task empty after the first item, that body steps off the door tile and works again one turn later (items at ticks 15 and 44; before: 15 and 30, one request ran on). The limit of ten extra ticks stays and is measured from the second to the third item. Step 5 wakes a body when its own action ends.

Step 3a: picking up, looting and chests run on the record.
- A body asks (task `INTERACT`) when it has arrived at the place it walked to and `tile_offer.first_takeable` offers something; passing over a thing takes nothing. A chest is taken on request only; the offer rule never named one.
- The walk-target routing (`InteractionPhase`) and `LootAction` are gone. `InteractionSystem.enforce` only ends a channel proposed to it; the old part (`InteractionComponent`) stays for step 4b.
- A request the thing gives nothing to is taken up (the task is emptied), so it is not repeated. A chest is emptied by one body in a tick.
- `src/actions/__init__.py` keeps the emptied package: its registry row and import contract lines are under `codebase/` and are a change of their own.

Step 4: paid work runs on the record (row `paid_shift`, target sort BUILDING), pays the part done, and the earlier starter comes first.
- The `WORK` task is only a request; the start asks `shift_startable` again. `SHIFT_START`, `SHIFT_TICKS`, `work_update` and `shift_done` are gone; `shift_held` asks the record.
- Who comes first is decided in the action step, not in the resolver: bodies are taken by (start tick, id) and a thing one body took is gone for the next (TARGET_GONE), so only one transfer per thing reaches the resolver, which still goes by id. A node with more charges left serves both.
- Also asking the record now: level of detail, and the step off a door tile.
- Ruling by rpg-planner (agreed by rpg-designer), after q1330: a shift stops at a collapse, so an exhausted body began one every 30 ticks and earned nothing. A shift is now takeable only when the body stays awake through the walk and the whole shift; else it sleeps first, in the open when it cannot pay a bed.
- **Divergence number: rpg-planner's** (a hit in the last tick stops the shift; a stopped shift pays the part).
- The allowlist row of the removed `SHIFT_TICKS` is deleted (rpg-planner); the frozen baseline keeps its row.
- Expectations changed (old -> new, rule): the worker's arrival task carried `shift_start` -> a plain request (the record holds the start); the router paid at the last tick -> the router only asks (ruling 9); a stunned worker at its paying tick got 0 -> 5 of 6 (ruling 14, collapse pays the part); a lapsed `WORK` task was "not held" by elapsed ticks -> by having no record (ruling 9); away from the inn the task ended through `shift_done` -> the request is taken up (ruling 8). Scenes that staged a shift by its task now stage a record.

- `registries/mechanisms.yaml`: the `town_services` binding and note that named the removed `work_update` now name `shift_wage` (content is rpg-planner's: please check).

Step 4b: the old part is removed and the saved form is `flat-sha256-v8`.
- Gone: `InteractionComponent`, `InteractionUpdate`, `InteractionPatch`, the builder methods, the phase `interaction_enforcement` and the class `InteractionSystem` (`can_take` is a plain function). The interrupt and kill cases of its `enforce` are the action step's stop reasons HIT, OUT_OF_REACH, CHOSE_OTHER and DIED.
- Resets dropped, each with the rule that covers it: the strategic pass and redirection (the `ask_stop` written beside each: a new choice stops the action); a failed transfer in `economy` (a transfer only comes from an action that is cleared in the same tick); `actor_validity` (a refused body is stopped by the action step, `acts_refused`); the act proposal (a worker cannot write the record).
- Readers now ask the record. Two of them now also see paid work, which the old part never held: the protector's "the leader stands and works" and the movement candidate list.
- The certification harvest scene no longer sets the old part.
- Old saves: the part is dropped; a task carrying a harvest at work (`INTERACT` with a held target) or a `shift_start` is emptied.
- Removed tests, with what they proved: the two `InteractionPatch` tests and `test_interaction_kind_changes_canonical_dict` (the part itself); `test_movement_interruption` (a move resets: `test_body_actions.py` stop reasons); the interaction cases of `test_trust_boundary_act_allowlist.py` (the field is gone); `test_a_shift_record_on_a_building_that_shares_the_node_id_is_left_alone` (the staged old part).
- Expectations changed (old -> new, rule): the record hashed only while set -> always, null when idle (saved form 8); the strategic fast path tuple and the pursuit test carried an "interaction reset" flag -> gone (the reset is dropped); "no interaction update" in tactical and strategic tests -> no action record or no stop asked.
- Pinned digest of the carried fixture: v7 `6ad9a34a14624a4f99c40478c9b68312467a0ada6accec8c22bffeae980d2630` (kept as the migration proof) -> v8 `a1ee1b7ff4889b1c0ccfeba7b9f0203affdf0ca8271e2d63501cafe23346c9bb`.
- Check q1348 on c7b264c4d8: 7140 passed, 1 failed (the v8 digest placeholder, pinned after it); mypy clean in q1347.
- Lists left to their owners: `codebase/baselines/*` rows for `InteractionSystem.enforce`, `registries/mechanisms.yaml` (`InteractionSystem`), `docs/performance/phase_inventory.{md,json}` (generated), `tuning_literal_baseline.yaml` (frozen), `docs/compliance/checklist.md`, `docs/parity_ledger/infrastructure.yaml`, `docs/guidelines/intentional_divergences.md`, `docs/entity/entity_aspect_relationship_diagram.mmd`, `docs/simulation_quality/quality_scoring_contract.md`.

Step 5a: wakes and the head start.
- One list in `interruption_settings.yaml` (`busy_wakes`: hit, threat, cry, need, target_gone, action_ended), one question in `src/engine/action_wake.py`, asked for every running action. The schema moved to `src/content/interruption_schema.py` (length limit).
- `cry` is a danger report first learnt on the tick before, or one that won the project switch (`report_wants_brain`).
- "Ended last tick" is a mark in the task payload (`ended_action`), as a finished swing leaves its outcome; no new stored field.
- A need wakes on the tick it comes to press and the next, and is weighed by the strategic pass on the first.
- Head start: carry on stands for "go on" and gets the row's `head_start` in `choose`, the one place. A busy body is compared with or without danger.
- Dropped for busy bodies: the gatherer's cadence hunger wake, and the wake when the strategic pass starts an engagement.
- Open (rpg-planner): when the woken plan has moved to another project, carry on is that project, not the running action; no bid stands for the old one. A gathering is then stopped by `ask_stop`; a shift goes on.
- Expectations changed (old -> new, rule): a held shift was woken by a threat on every tick -> every second tick (a lasting threat does not wake every tick); its wake is asked of `action_woken`.
- Scene of a body with goods and no goal, leftover town walk (rpg-planner, q1356): the human now gathers and hands in at the guild within the 200 ticks, so a goal ends during the scene. Old: no walk but the leftover one is ever written without a goal. New: in the tick a goal ends its own walk may still stand; the tick after it must be gone. The game's rule is unchanged.
- The open point on a moved plan is answered: a new plan that names another place stops every running action (step 5b).

Step 5b: the plan of a body at work, the scenes, the documents.
- A new long-term plan for a place the body does not stand at stops every running action.
- Cause seen in the failing scenes (trace job q1369): at its usual turn (ticks 139 and 239, body 1) the starving worker's plan went from hunger to fatigue with no wake, report or foe in sight. So the strategic pass weighs a body with a running action only on an event (a need come to press, a new danger report, a body in sight it may start a fight with). The scenes are green with their expectations untouched (q1371).
- `evaluate_all_strategic_intents` also weighs by cadence; nothing in the game calls it, so it is unchanged.
- Scenes: `test_a_body_at_work_through_the_kernel.py` and `test_the_game_follows_a_changed_action_row.py`; the older `test_gathering_takes_the_rows_ticks.py` and `test_a_shift_stopped_halfway_pays_its_part.py` already cover hard hits, leaving in the tick of the choice and the part of a stopped shift.
- Staged in the scenes: the light blows and the collapse (numbers written between two ticks), the two records at one tree. Both kinds of the cry scene are human (only human archetypes declare a `defend_weight`).
- Every field of a row has a reader. `serves_need` and `head_start` are checked at their one reader, not by a world outcome.
- The "action was stopped" event is the one of step 2 (`action_stopped`, from the observability extraction, unscored).

Repairs after the two reviews (rpg-planner's rulings; details in plan.md):
- A body at work weighs its plan on a new danger report and a need come to press (each with its switch) and when its action ends or stops; it looks for no fight.
- One rule after the plan is settled asks the stop, in place of the three asks beside a walk target; an action that starts in the same tick counts as running.
- An action starts only after the last step's time; a request without the stamina is taken up; the load refuses a row the code cannot use.
- `busy()` and `Busy` are removed (no caller in the game): the answer to "busy" is the record itself. This changes Scope 1's "one question".
- Expectation changed (old -> new, rule): the test of a present threat at a shift asserted only that the whole wage was not paid, under the name "no wage" -> it asserts the part done is paid (ruling 14 of step 4).

Repairs after the wide checks (rulings 7 to 12):
- A body that carries food it can eat has no earn step (`carries_food`, reason `CARRIES_FOOD_NO_EARN`), read by the sale, the shift, the earn step, the known-work reader and the SEARCH blocker when a step is chosen (a body that gets food on its way to a visit finishes it: the door does not ask); it sells no surplus while it carries that food. A hunger goal with no open step has no target, so the goal pass skips it and opens no project (read, not run).
- Two scenes changed their staging, not what they expect (seen in recordings of both). `test_a_gatherer_that_becomes_hungry_goes_to_eat` wrote a new request the instant a piece of work ended, so the body never decided; it now decides for itself. In `test_a_harvester_weighs_its_goals_on_its_way` each step takes 30 ticks: with the decision right after an ended action the body already worked at the second node when it was asked, and a body at work looks for no fight. A longer walk cannot be staged, since a node is chosen only from some two tiles away. The test now asserts that the body walks, and its control waits 120 ticks for the second stone, not 80.

## Test Summary
Last checks, on the finished code (after them only one scene file and ticket text changed; the scene file was run again):
- q1406 on dcf05a9ffd, every game scene: 1,083 passed, one failed: `test_defeat_deaths_are_recorded_in_unscripted_corpus_play`, a known red of main.
- q1407 on dcf05a9ffd, integration and simulation quality: 1,639 passed, six failed: the known `test_bravery_quartile_combat_rate_2x`, and five cases of `test_a_harvester_weighs_its_goals_on_its_way`, whose staging was repaired after that commit. q1409 on 6196de8092: all five pass.
- q1408 on dcf05a9ffd, units, architecture and static tests: 12,152 passed; mypy 0.

Earlier steps (history; what they call open was settled before the last checks):
Step 5a: job q1354 on c40accb37c: 8937 passed, 2 failed, mypy clean. Both failures repaired (the threat cadence test; a moved constant put back in the scheduler). Job q1355 on a7db21dd4f (unit engine, architecture, the hungry worker scene): 4229 passed, mypy clean.
Step 4, job q1330 on d431fc7f17: 5191 passed, 8 failed, mypy clean. Four were follow-ups and are repaired (access row, place-lookup allowlist, my treasury test; in q1332 they pass). Open:
- `test_an_exhausted_hungry_body_eats_between_its_shifts` (3 cases): **question for rpg-planner, not patched.** With no inn the body now starts 26 shifts where it started one (ticks 40, 159, then every 30). Inferred, not proven: it is near the collapse line, a collapse now stops a shift (rule 14, plan section 3) where a held shift ran on, and after each short sleep it starts another.
- `test_bravery_quartile_combat_rate_2x`: also fails on 53168c5c69, before step 4 (job q1333); not looked into here.
Step 2: health gate and import contracts pass. Queued job q1310 on a9a4d94053: 82 failed, 12014 passed, and mypy errors. A first round of fixes is committed after it and has not been run. A second run repaired the listed causes: gathering needs no full bar in the router either (one list, `ACTS_NEEDING_NO_BAR`). The "moved" law is proved on the action step alone, because the pipeline removes a movement written into its input.

Step 3a: the check on 59ae4eefa5 had 18 red tests and two type errors. Repaired after it: the tests that staged the old channel now stage an action record one tick from done, or let the body's own decision ask (the tile-choice scene).

Found by the online checks after the close: two new scenes built their own kernel (they now step `scenario_kernel` of the shared runner, which `run_scenario` itself uses; the check is unchanged), and the recorded live signals still named the removed phase `interaction_enforcement` (in all 16 ticks only that name and the phase count differ; every cost and mode is the same).

## Files Changed
- codebase/structure/importlinter.toml
- codebase/structure/package_registry.jsonl
- config/simulation_quality/scoring_weights.yaml
- data/content/actions/action_rows.yaml
- data/content/actions/action_settings.yaml
- data/content/strategy/interruption_settings.yaml
- data/content/world/resources.yaml
- docs/architecture/performance_optimization_decisions.md
- docs/core/dirty_state_and_dependency.md
- docs/core/entities.md
- docs/core/state.md
- docs/core/update_intents.md
- docs/engine/authoritative_mutation_pipeline_contract.md
- docs/engine/authoritative_pipeline.md
- docs/engine/authoritative_refinement_contract.md
- docs/engine/capability_registry.yaml
- docs/engine/contracts/infrastructure_overview.md
- docs/engine/contracts/substrate_baseline_contract.md
- docs/engine/contracts/supported_gameplay_surface.md
- docs/engine/contracts/tactical_contract.md
- docs/engine/deterministic_execution.md
- docs/engine/kernel.md
- docs/engine/known_limitations.md
- docs/engine/matrices/progression_surface_matrix.md
- docs/event_ledger/entity.yaml
- docs/guidelines/design_patterns.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/03_economic_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- docs/mechanics/resource_conservation_contract.md
- docs/parity_ledger/infrastructure.yaml
- docs/parity_ledger/strategic_cognition.yaml
- docs/parity_ledger/town_resource.yaml
- docs/performance/baseline_invalidation_ledger.md
- docs/performance/benchmark_identity_schema.md
- docs/performance/phase_inventory.json
- docs/performance/phase_inventory.md
- registries/mechanisms.yaml
- src/actions/harvest.py
- src/actions/loot.py
- src/ai/goals/food_observation.py
- src/ai/goals/live_record_route.py
- src/ai/goals/opening_steps.py
- src/api/presenters/state_presenter.py
- src/certification/scenarios.py
- src/content/action_schema.py
- src/content/actions.py
- src/content/interruption_schema.py
- src/content/interruption_settings.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/schema.py
- src/core/action_record.py
- src/core/builder.py
- src/core/busy.py
- src/core/conservation.py
- src/core/decision_bids.py
- src/core/dirty.py
- src/core/hold_mode.py
- src/core/registries.py
- src/core/state.py
- src/core/update_models/README.md
- src/core/update_models/body.py
- src/core/updates.py
- src/engine/access_audit/declarations.py
- src/engine/action_apply.py
- src/engine/action_wake.py
- src/engine/apply.py
- src/engine/building_arrival.py
- src/engine/candidate_selector.py
- src/engine/checkpoint.py
- src/engine/checkpoint_fields.py
- src/engine/checkpoint_schema.py
- src/engine/compactor.py
- src/engine/danger_reports.py
- src/engine/decision/decide.py
- src/engine/domain/action_router.py
- src/engine/domain/core_actions.py
- src/engine/economy.py
- src/engine/interaction.py
- src/engine/interruption.py
- src/engine/lod.py
- src/engine/patches.py
- src/engine/phase_graph.py
- src/engine/pipeline.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/actor_validity.py
- src/engine/pipeline_phases/body_actions.py
- src/engine/pipeline_phases/interactions.py
- src/engine/pipeline_phases/trust.py
- src/engine/scenario_checkpoint.py
- src/engine/scheduler.py
- src/engine/tactical.py
- src/engine/tactical_objective.py
- src/engine/tile_offer.py
- src/engine/work_shift.py
- src/engine/work_wake.py
- src/entities/archetype_factory.py
- src/observability/event_extractor.py
- src/observability/extraction/resources.py
- src/perf/benchmark_record.py
- src/systems/harvest_system.py
- src/systems/strategic_systems/blocker_lifecycle.py
- src/systems/strategic_systems/intelligence.py
- src/systems/strategic_systems/redirection.py
- src/systems/strategic_systems/work_and_plan.py
- src/systems/world_systems/generator.py
- src/systems/world_systems/harvesting.py
- tests/architecture/test_cause_record_is_an_observer.py
- tests/architecture/test_cognition_state_has_no_flat_fields.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/helpers/act_proposal_scenes.py
- tests/integration/domains/adventure/test_harvest_to_event.py
- tests/integration/kernel/test_a_node_is_gathered_by_one_held_work.py
- tests/integration/kernel/test_resource_conservation.py
- tests/integration/kernel/test_resource_conservation_v2.py
- tests/integration/optimization/test_force_full_scan_phase_compliance.py
- tests/integration/pipeline/test_transaction_completion.py
- tests/integration/scenarios/test_a_broke_hungry_worker_earns_and_then_eats.py
- tests/integration/scenarios/test_a_broke_hungry_worker_that_earned_goes_to_the_meal_not_a_second_shift.py
- tests/integration/strategic/test_a_harvester_weighs_its_goals_on_its_way.py
- tests/integration/world/group_window_reader.py
- tests/integration/world/test_child_newborn_in_a_live_group.py
- tests/integrity/test_logic_guards.py
- tests/mechanic_scenarios/test_a_body_at_work_through_the_kernel.py
- tests/mechanic_scenarios/test_a_body_with_goods_and_no_goal_stays_where_it_is.py
- tests/mechanic_scenarios/test_a_carcass_eaten_on_its_decay_tick_leaves_on_time.py
- tests/mechanic_scenarios/test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py
- tests/mechanic_scenarios/test_a_dead_body_leaves_resources_of_what_it_is_made_of.py
- tests/mechanic_scenarios/test_a_gatherer_that_grows_hungry_goes_to_eat.py
- tests/mechanic_scenarios/test_a_gatherer_with_goods_keeps_its_progress_through_the_real_tick.py
- tests/mechanic_scenarios/test_a_hungry_body_with_coin_looks_for_an_inn.py
- tests/mechanic_scenarios/test_a_looter_takes_what_fits.py
- tests/mechanic_scenarios/test_a_shift_stopped_halfway_pays_its_part.py
- tests/mechanic_scenarios/test_act_proposal_interaction_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_act_proposal_invalid_actor_row_e.py
- tests/mechanic_scenarios/test_act_proposal_services_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_an_exhausted_hungry_body_eats_between_its_shifts.py
- tests/mechanic_scenarios/test_an_idle_body_leaves_the_door.py
- tests/mechanic_scenarios/test_an_item_a_body_cannot_carry_hides_nothing_else.py
- tests/mechanic_scenarios/test_gathering_takes_the_rows_ticks.py
- tests/mechanic_scenarios/test_goods_received_and_given_on_one_tick.py
- tests/mechanic_scenarios/test_only_a_tool_user_gathers_a_material.py
- tests/mechanic_scenarios/test_split_stack_transfers_conserve_goods.py
- tests/mechanic_scenarios/test_the_game_follows_a_changed_action_row.py
- tests/mechanic_scenarios/test_treasury_upkeep_pays_a_town_wage.py
- tests/unit/ai/test_food_observation.py
- tests/unit/ai/test_need_project_repoints_from_earn_to_consume.py
- tests/unit/combat/test_combat_reward_hardening.py
- tests/unit/content/test_action_rows.py
- tests/unit/core/test_action_record.py
- tests/unit/core/test_canonical_hash_status_effect.py
- tests/unit/core/test_entity_integrity.py
- tests/unit/core/test_hardening_e5.py
- tests/unit/core/test_held_intent.py
- tests/unit/core/test_interaction_recovery.py
- tests/unit/core/test_migration_proof.py
- tests/unit/core/test_p1_semantic_hardening.py
- tests/unit/domains/optimization/test_component_patches.py
- tests/unit/engine/canonical_reference.py
- tests/unit/engine/test_a_body_killed_this_tick_finishes_no_work.py
- tests/unit/engine/test_a_thing_is_taken_by_an_action.py
- tests/unit/engine/test_a_tile_offers_the_first_thing_a_body_can_take.py
- tests/unit/engine/test_action_wake.py
- tests/unit/engine/test_body_actions.py
- tests/unit/engine/test_canonical_digest_equals_reference.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_checkpoint_old_interaction.py
- tests/unit/engine/test_danger_reports.py
- tests/unit/engine/test_earn_shift.py
- tests/unit/engine/test_errand_step.py
- tests/unit/engine/test_fight_record.py
- tests/unit/engine/test_gather_capability.py
- tests/unit/engine/test_hash_scheduler.py
- tests/unit/engine/test_hunger_arrival_at_a_shop.py
- tests/unit/engine/test_idle_body_steps_off_the_door.py
- tests/unit/engine/test_interaction_unknown_item_diagnostic.py
- tests/unit/engine/test_loot_respects_the_food_taboos.py
- tests/unit/engine/test_proof_digest_contract.py
- tests/unit/engine/test_sleep_debt_stages.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- tests/unit/engine/test_trust_boundary_act_allowlist.py
- tests/unit/entities/test_entity_identity_resolver.py
- tests/unit/observability/test_action_stopped_event.py
- tests/unit/perf/test_benchmark_record.py
- tests/unit/perf/test_long_run_record.py
- tests/unit/perf/test_proof_digest_populated_parity.py
- tests/unit/resource/test_a_looter_takes_what_fits.py
- tests/unit/resource/test_harvest_channeling.py
- tests/unit/resource/test_loot_aborts_when_overweight.py
- tests/unit/resource/test_loot_live_path.py
- tests/unit/resource/test_resource_conservation_regression.py
- tests/unit/resource/test_resource_contract.py
- tests/unit/resource/test_resource_v2_boundary.py
- tests/unit/social/test_social_lifecycle.py
- tests/unit/social/test_social_party_regression.py
- tests/unit/strategic/test_a_body_at_work_weighs_its_plan_on_an_event.py
- tests/unit/strategic/test_a_new_plan_stops_the_work.py
- tests/unit/strategic/test_fused_strategic_pass_fast_path_characterisation.py
- tests/unit/strategic/test_intelligence_routine_blockers.py
- tests/unit/strategic/test_pursuit_objective_survives_the_off_cadence_strategic_pass.py
- tests/unit/strategic/test_redirection.py
- tests/unit/strategic/test_strategic_hardening.py
- tests/unit/strategic/test_strategic_lifecycle_v2.py
- tests/unit/strategic/test_strategic_regroup_keeps_the_step_time.py
- tests/unit/tactical/test_objective_pursuit_coverage.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_interaction_system.py
- tests/unit/world/test_work_shift_pays_a_wage_from_the_inns_purse.py
- tools/test_architecture/name_switch_scan.py

## Completion Summary
A body has one record of what it is doing. Gathering, picking up, looting, opening a chest and paid work run on it, each with its length in a data row; one step stops, ends and starts them, and the effect comes at the end. A body at work thinks again only on an event. The old interaction part, its phase, two harvest systems and two action modules are gone. Saved form 8. Eating, trade, craft, repair, lessons and the swing follow on the same record as their own changes.
