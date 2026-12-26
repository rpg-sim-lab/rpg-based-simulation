---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
phase: inprogress
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Title
Cognition design item: every action is a scored, traceable brain decision with per-kind data, so flee vs hunger and similar trade-offs are reasoned and can be balanced

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Owner direction, 2026-12-09 (#1045 7548260204): "every action from any entity must come from a reasonable thinking center (basically their brain), so that we can balancing out things in the future, imagine a scenario where an entity have extreme dangerous place, they must flee first although they are very hungry".

Owner timing (#1045 7548291017): "Inventory now, rework in cognition". This is the rework, a design item of the cognition milestone after M1, beside design topics B1-B7 (docs/plans/systemic_world/cognition_milestone_design.md). The inventory comes first: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED.

Filed by rpg-planner on 2026-12-09. Not dispatched until M1 ends.

**Owner design decision, 2026-12-12 (#1093 7651336050): scored proposals are the core of the milestone.**
- Each need, goal or reflex proposes an action with an urgency on one shared scale held in data; the best score wins.
- Danger competes with eating instead of vetoing it.
- Safeguards: a switching margin or minimum commitment against flip-flopping; physical limits stay hard rules.
- It builds on the reflex inventory (#1096).
- **Day and night are a factor on scores** (owner, 2026-12-12, #1093 7651559173): one shared formula with per-kind numbers in data. No "if day / else night" logic and no per-species condition in decisions.
- During M1, no new reflex conditions are added unless something is seriously broken. The starving-body eating fix (7651230714) still ships; this design replaces its condition.

## Scope
1. **Design first (rpg-designer, design-only)**, as a new topic in the cognition design doc. It covers:
   - the shared urgency scale (decided, see above): its range, its data file, and how each proposer maps onto it;
   - the switching margin or minimum commitment, held in data;
   - how each inventoried reflex becomes a scored candidate in the brain (one arbitration, not a fixed pre-list);
   - the trade-off rule between danger and needs: extreme danger can outweigh extreme hunger, and the reverse; reasoned, not ordered;
   - per-kind data for the weights and thresholds (no kind list in code; kinds by properties, owner 11-22);
   - what stays a hard law (for example a body that cannot move), if anything, and why;
   - the cost bound (owner 12-08: about 90% at 1x beats 99% at 3-5x);
   - the trace (every decision with its runners-up, building on #1084);
   - the works/doesn't signal and the measures against the A2 baseline.
   The owner approves the design before code.
2. Build in slices, with no off switch (owner #1093 8024911069). Each slice has Bible 04, parity, divergence and mechanisms.yaml rows in the same change.
3. Constants such as EAT_CARRIED_MIN_HUNGER and REST_MIN_SLEEP_DEBT move to data where the design keeps them.

## Out of Scope
- The inventory and trace (the M1 ticket).
- Balance tuning beyond the design's defaults.

## Acceptance Criteria
- An owner-approved design topic exists in the cognition design doc.
- no action path bypasses the brain's arbitration, except the design's named hard laws: the inventory check is re-run and shows 0.
- Tests show the trade-off both ways: a very hungry body in extreme danger flees, and a starving body at low danger eats. Unit rows on the comparison are enough; slice 1 has one kernel scenario, with a control (owner #1093 8024911069).
- The wounded starving worker is a test row (a unit row since #1093 8024911069; found 2026-12-12; frontier_living_world seed 42, hp 2, hunger 100, food in its pack, an idle hostile 12 tiles away in view). It eats because eating outscores an idle danger, not because of a starving-line condition. With the hostile acting on it, the outcome follows from the scores and the trace shows both proposals. Source: TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT.
- The same scene with a body whose profile makes `safety_pressure` high (above 0.75; catalog spawns, risen, newborns) also ends in the meal. The M1 fix does not cover it: `safety_retreat_warranted` (src/engine/tactical.py) runs before the eat steps and still reads every present-threat term (found by reading, 2026-12-12 review of ebe778f96; not run).
- A starving day-active body in the dark that knows no food sleeps, then searches at dawn: resting where it stands is a proposal like any other and needs no building as its target. Today a goal with no target is skipped in the goal competition (src/systems/strategic_systems/intelligence.py), and the sleep goal names no target when no bed is in reach, so such a body sleeps only by collapsing (TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE; read in the code, and in the goal-choice trace at da38ebb3). The design also covers planning ahead of dusk (the dark hours count in the hunger pull, as walking time does now). The night sight rule gets no hunger exception (owner, 2026-12-12, #1093 7651419538).
- Two night cases the factor design settles; neither was approved as a condition of its own (#1093 7651559173):
  - A body at hunger 95+ at night that can sense some of its food places but not all. Today one class it cannot sense closes the whole search, so only small_plant_eater gets the night search (worked out by hand from the sense data, not run).
  - A body that knows a settlement, or its home, and looks for food in the dark. Today the darkness check in `_search_step` blocks the walk to a known place as well as the search.
- The general interruption rule (a stimulus strength against the held action's hold strength, both numbers in data; built for sleepers in TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE) absorbs the other wakes in src/engine/scheduler.py: a held shift under threat, a gatherer carrying food, a held move under a pressing need (`_is_need_woken`), and an adjacent unengaged hostile (`_is_woken`). Light and heavy sleepers are a number per kind.
- A scene with two near-equal urgencies does not flip-flop: the action changes only past the switching margin.
- ~~The hunger and starvation guard rows (11-19 rule) and the B7 measures are reported against the A2 baseline.~~ Dropped by rpg-planner, 2026-12-24: the owner replaced per-PR full-world runs with the daily batch and milestone reviews (#1093 8024911069).

## Related Tickets
- TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED (the inventory, first)
- TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT (the M1 fix whose condition this replaces)
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1 (parent)
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP (related: needs pre-empting plans)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/engine/tactical.py, src/engine/tactical_rest.py, src/engine/tactical_avoid.py, src/ai/goals/

## Assumptions / Open Questions
- The order inside the cognition build (before or after C2) is set when the design is approved.
- Runs need an S9 and pushes an S10. Test-expectation and value changes are owner asks.

## Durable state, lifecycle and clocks
Design v3 adds two durable records in slice 1, each in its checkpoint, state hash and merge rule, left out of the hash when empty:
- the held intent on the task component: action, optional typed subject, since which tick. Only the brain writes it; every brain decision writes or clears it, and it can outlive the task.
- a count of hits taken since first fleeing, per opponent, on the fight record. Only the fight-record patch writes it, and it ends with the fight.

Four small PRs come before slice 1: resting in place never walks, one threat reading (TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES), a finished flight leg wakes the brain (TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS), and the current goal keeps its live score (TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE).

Slice 1 lands as two PRs (rpg-planner, 2026-12-24): the data, arithmetic and records first with nothing calling them, then the whole switch-over with its scenario. The slice also builds the flight hold (owner #1093 8025134361): TCK-20261223-A-DECIDED-FLIGHT-HOLDS-WHILE-THE-THREAT-HOLDS and TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS do not close with it: their strict xfail markers and both tickets stay, to be rechecked on the merge with #1331 (rpg-planner, 2026-12-25, q505).

## Problem
A fixed reflex list decides some actions before the brain, the same for every kind, so trade-offs cannot be reasoned or balanced.

## Approach
Design topic, then owner approval, then slices.

## Revert Path
Revert the slice commits.

## Implementation Notes
PR 1 (TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER) added the numbers, the arithmetic and the two saved records. PR 2 is on this branch; deviations, per step, are in the plan.

- 2.3, one decision in the brain: with danger, or a chosen fight in view, the tactical pass compares flight or keeping away, the strike, eating here and carrying on once (`decision.decide`). The reflex blocks, `tactical_flight_guard.py` and the two early returns in `engine/domain/cognition.py` are deleted.
- Two enemies (designer's answer): a strike answers only the danger of the kind of threat it is aimed at. No defence strike on a near foe that was not chosen. A lethal last blow lowers the chance to win.
- 2.4: the router reads the held intent, and a walk that won the comparison leaves the hostiles it weighed.
- 2.5: the goal layer reads the scored brain, a sighted fight earns a pass (ruling 2526), and a cornered body leaves an idle stranger alone.
- 2.6: a resolved swing, a hit and an idle held strike in reach wake the brain; a fight the pass started is taken up on the next tick. The flight-leg wake is not on this branch.
- Cost: one perception-gate call per body for judgements, one danger reading per body per pass, company radius tested first, ending test only near the brain turn.
- Docs step here: `registries/mechanisms.yaml` (`scored_decision` is `partial`) and an atlas card. The card is in the card mapping (q505), so the atlas test no longer lists `scored_decision` as unmapped. Also done: Mechanics ch04 and ch02 section 7, `tactical_contract.md`, `kernel.md`, divergences 2.294-2.296, and a kernel scenario for a struck wolf with and without a way out. The parity ledger, the AGENCY-07 lines and `cognition_milestone_design.md` section 3 wait for the milestone.
- 2.7: one record per comparison under `OBS_REFLEX_TRACE`; the reflex ids with no emission site, `ReflexGate` and `REASON_TO_REFLEX` are removed. Its rows have not been run.
- Step 2.8 (final scan) is not done. PR body limits are in plan.md.

- Step 2.2 bullet C2, missed at first, landed after the docs step: `recently_fought` reads the engagement hold (21 ticks), so permission and `engagement_candidates` go from 10 to 21 ticks (divergence 2.297). Its rows have not been run.
- q518 rulings applied: the ruled rows are restated (a landed blow or a chosen fight), a cover row for a fleeing wounded body added, ch02 and ch04 lines. `test_tactical_legality_filtering` is left red: the defence order does not read line of sight. Not run.
- Limit seen in the step 21 trace (side-attacker scene, "the report names nobody"): congestion (`resolve_blocker`) suspends the chase at tick 18, and at tick 28, adjacent with the attacker only near and no longer chosen, no strike is offered.

## Test Summary
Result: partial runs only, none of the whole suite, none at the branch head. Short run q678 (`out_pr2_short1`, head c7870c9fe): 226 passed, 1 failed, 4 xfailed; no new mypy error; import contracts 17 kept, 0 broken; code health OK. The failure was the timid-pair control in tests/mechanic_scenarios/test_combat_engage_objective_kind_through_kernel.py. Probe q680 (`out_pr2_probe_gov1`, head bb07d6b01) showed it the same under a pinned and a real governor, with the striking body cornered at the world's edge. The control was restated after that and has not been run.

## Files Changed
- docs/mechanics/02_combat_laws.md, docs/mechanics/04_strategic_cognition.md, docs/engine/contracts/tactical_contract.md, docs/engine/kernel.md, docs/guidelines/intentional_divergences.md
- tests/mechanic_scenarios/test_a_struck_animal_flees_or_turns_on_its_attacker_through_kernel.py
- agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md
- agent-working/tickets/inprogress/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA.md
- data/content/strategy/decision_settings.yaml
- docs/brainstorm/rpg_feature_atlas.html
- registries/mechanisms.yaml
- src/engine/appraisal.py
- src/engine/decision/decide.py
- src/engine/decision/threat_reading.py
- src/engine/domain/cognition.py
- src/engine/felt_swing.py
- src/engine/tactical.py
- src/engine/tactical_avoid.py
- src/engine/tactical_flight_guard.py (deleted)
- src/engine/tactical_hold.py
- src/engine/tactical_objective.py
- src/engine/tactical_rest.py
- src/engine/tactical_threat.py
- src/world/motivation/pressure_resolver.py
- tests/architecture/faction_verdict_sites.yaml
- tests/architecture/tuning_literal_allowlist.yaml
- tests/mechanic_scenarios/test_flight_weighs_free_swing_through_kernel.py
- tests/unit/core/test_held_intent.py
- tests/unit/engine/decision/test_decide.py
- tests/unit/engine/decision/test_switch.py
- tests/unit/engine/test_a_starving_body_eats_with_an_idle_enemy_in_sight.py
- tests/unit/engine/test_biological_needs.py
- tests/unit/engine/test_eat_carried_before_travel.py
- tests/unit/engine/test_in_danger_reads_a_hit_the_subject_felt.py
- tests/unit/engine/test_loot_respects_the_food_taboos.py
- tests/unit/engine/test_perc02a_review_night_clock_and_lodging.py
- tests/unit/engine/test_pressure_perception_consumers.py
- tests/unit/engine/test_safety_retreat_needs_present_threat.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- tests/unit/tactical/test_flight_weighs_free_swing.py
- tests/unit/world/test_motivation_pressure_resolver.py
- tests/unit/world/test_perc02a_senses_signals_night.py
- src/engine/perceived_neighbours.py
- src/engine/power_judgement.py
- tests/integration/campaigns/test_catalog_entity_spawn_wiring.py
- tests/mechanic_scenarios/test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py
- tests/mechanic_scenarios/test_conflict04_movement_layer.py
- tests/unit/combat/test_chokepoint_hold.py
- tests/unit/core/test_decision_bids.py
- tests/unit/engine/decision/test_goal_layer.py
- tests/unit/engine/test_combat_relation_projection.py
- tests/unit/engine/test_lodging_kernel_is_pinned.py
- tests/unit/strategic/test_expanded_goals.py
- tests/unit/strategic/test_retreat_ends_with_its_threat.py
- tests/unit/tactical/test_attacker_outranks_group_target.py
- tests/unit/tactical/test_low_hp_retreat_gate.py
- tests/unit/tactical/test_surv07_hunt_project_grid.py
- tests/unit/tactical/test_surv07_precedence_grid.py
- agent-working/tickets/todos/TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY.md
- agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/rpg-designer-scored-brain-two-enemies-answer.md
- agent-working/tickets/todos/TCK-20261223-A-RECRUITMENT-OFFER-PASSES-ONLY-BETWEEN-BODIES-THAT-UNDERSTAND-EACH-OTHER.md
- agent-working/tickets/todos/TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS.md
- data/content/strategy/interruption_settings.yaml
- src/ai/goals/base.py
- src/ai/goals/present_threat.py
- src/ai/goals/scorers.py
- src/core/decision_bids.py
- src/engine/candidate_selector.py
- src/engine/decision/danger_reading.py
- src/engine/decision/motive.py
- src/engine/decision/strike_candidates.py
- src/engine/domain/action_router.py
- src/engine/hostility.py
- src/engine/interruption.py
- src/engine/observed_acts.py
- src/engine/pipeline_phases/actions.py
- src/engine/work_wake.py
- src/systems/strategic_systems/entity_target_objective.py
- src/systems/strategic_systems/work_queue.py
- tests/mechanic_scenarios/test_combat_judgement_withdrawal.py
- tests/mechanic_scenarios/test_town_answers_an_attack.py
- tests/unit/actions/test_action_routing_withheld_action.py
- tests/unit/combat/test_capability_driven_targeting.py
- tests/unit/engine/canonical_reference.py
- tests/unit/engine/decision/__init__.py
- tests/unit/engine/decision/helpers.py
- tests/unit/engine/decision/test_caution_safety.py
- tests/unit/engine/decision/test_fight_wakes.py
- tests/unit/engine/decision/test_flight_hold.py
- tests/unit/engine/decision/test_read_danger.py
- tests/unit/engine/decision/test_strike_candidates.py
- tests/unit/engine/decision/test_two_enemies.py
- tests/unit/engine/test_engaged_adjacent_hostile_takes_no_stored_step.py
- tests/unit/engine/test_power_judgement.py
- tests/unit/tactical/test_no_strike_on_sight_and_the_lethal_blow.py
- tools/mechanism_registry/mechanism_atlas_card_mapping.py
- tests/unit/tools/test_mechanism_atlas_regenerate.py
- tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py
- src/engine/engagement_hold.py
- tests/unit/domains/combat_engagement/test_engagement_candidates.py
- tests/unit/engine/test_attack_permission_is_symmetric.py
- src/engine/scheduler.py
- tests/helpers/chosen_fight.py
- tests/integration/observability/test_a_dead_body_is_not_a_perceived_threat_through_the_real_kernel.py
- tests/integration/observability/test_starving_wounded_merchant_eats_through_the_real_kernel.py
- tests/mechanic_scenarios/test_act_proposal_effects_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_combat_engage_objective_kind_through_kernel.py
- tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py
- tests/mechanic_scenarios/test_newborn_first_decision_through_the_kernel.py
- tests/mechanic_scenarios/test_the_event_file_names_the_attacker.py
- tests/unit/ai/test_retreat_escalates_on_the_need_scale.py
- tests/unit/combat/test_anti_stalemate.py
- tests/unit/combat/test_engagement_behavior.py
- tests/unit/combat/test_panic_flight_needs_a_present_threat.py
- tests/unit/combat/test_tactical_destinations.py
- tests/unit/combat/test_tactical_legality.py
- tests/unit/combat/test_tactical_wound_scar_wiring.py
- tests/unit/core/test_p1_semantic_hardening.py
- tests/unit/engine/test_action_task_does_not_move.py
- tests/unit/engine/test_born_body_decides_on_its_first_tick.py
- tests/unit/engine/test_earn_shift.py
- tests/unit/engine/test_held_pursuit_redecided.py
- tests/unit/engine/test_tactical_objective_arrival_rule.py
- tests/unit/movement/test_mob_leashing.py
- tests/unit/social/test_domain_7_social.py
- tests/unit/tactical/test_habit_bias_action_style_wiring.py
- tests/unit/tactical/test_target_stickiness.py

## Completion Summary
Not complete; this ticket stays in progress after PR 2 (slice 1). Remaining: the final scan (step 2.8), the parity rows (at the milestone), and a run at the final head. The acceptance criteria are not yet ticked.
