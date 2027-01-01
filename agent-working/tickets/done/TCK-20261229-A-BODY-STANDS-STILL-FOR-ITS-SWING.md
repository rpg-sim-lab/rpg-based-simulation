---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING

## Title
A blow takes a swing: the body stands still, and the hit lands at its end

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
files 22; src 100-250; layers 4

## Request Summary
Owner decision #1093 8178806107 (replaces the length and the moment of damage of 8178674240):
1. The swing takes half of the time between blows, and the creature stands still for it.
2. The damage lands at the end, even if the target has walked away.
3. Nothing breaks off a swing except the striker's death or collapse; the striker cannot break it off itself.
4. The blow is lost if the target is already dead or safe inside a building.
5. After the swing the creature can move, but waits for the other half before the next blow.
It counts for melee blows, arrows and direct spells.

## Scope
1. A blow is a row and an entry of the common action record; the record keeps the time, combat lands the hit.
2. The half is one number in data; a skill's row may name its own share, below 1.
3. Bar, stamina and a skill's rest are paid at the start. Reach and sight are asked at the start only.
4. An event for a swing that landed on nobody. Bible chapter 2, divergence, scenes.

## Out of Scope
- Area spells (their own cast time, on their chosen place) and the present instant blow around a body.
- Placing points at a level-up stays instant.

## Acceptance Criteria
- [x] Two standing fighters strike at today's rate. (`test_two_bodies_that_stand_and_fight_strike_as_often_as_with_a_swing_of_one_tick`)
- [x] A wolf after a walking person strikes more than once and never more often than with a swing of one tick. (`test_a_wolf_after_a_walker_lands_more_than_one_blow_and_no_more_than_with_a_swing_of_one_tick`) "Clearly less often" is not true yet and moves to TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES: a chaser loses a tick when it arrives, with either swing.
- [x] A body killed in its swing lands nothing; a target that enters a building is not hit. (`test_a_swing_on_nobody_is_told_with_its_reason`, `test_a_lost_blow_lands_nothing`)
- [x] A target that walked away is hit. (`test_the_blow_lands_at_the_end_of_the_swing_also_on_a_target_that_walked_away`)
- [x] A target that perceives the swing decides at its start; of two equal fighters the second blow lands at most 2 ticks after the first. (`test_the_target_that_perceives_its_striker_is_woken`, `test_the_second_of_two_equal_fighters_lands_its_first_blow_at_most_two_ticks_after_the_first`)
- [x] The share changed in data only changes the swing. (`test_the_swing_is_a_share_of_the_time_between_two_blows`; two standing fighters strike as often with a share near 0)

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP and TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (both first)
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (directly before this)
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (its guess of blows on the way uses the longer gap)

## Related Docs
docs/mechanics/02_combat_laws.md; divergence number at build time

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING/

## Related Code Areas
src/engine/walking_clock.py, src/engine/combat.py, src/core/updates.py, src/core/navigation_component.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
No new field: the unfinished blow is an entry of the action record, from the start of the swing to its landing or the striker's death or collapse.

## Problem
A pursuer strikes and steps in the same breath, so a body that walks away is hit as often as one that stands.

## Approach
One more row and sort of the action record; combat keeps the hit.

## Revert Path
Revert the commit; an old save with an open swing loads with an idle body.

## Implementation Notes
Step 1 of plan.md section 6 (nothing changes in play; no blow uses the row yet):
- Row `blow` (sort `strike`) and the columns `share`, `stopped_by`, `paid`; a skill row's `swing_share`.
- The id of the normal attack or skill a swing began with goes into the record's existing field `ActionRecord.what`; no new saved field.
- `ticks_between_blows` (src/engine/blow_time.py), `foe_of` (the six places), `verify_blow_landing` and `land_blow`.
- For step 2: `stopped_by` and `paid` have no reader yet; `leash_return_update`, `swing_target_left` and the saliency of perceived neighbours still read the task's target only (not among the six places).

Step 2, first half (a blow starts a swing and lands at its end; the body stands still):
- `src/engine/swing.py` builds the record (action `blow`, the skill id in `what`). A swing of one tick lands at once.
- The action phase starts blows and lands swings in one order by body number; a swing due this tick has its own trigger. A landing's rank for a contested tile is what is left of the striker's bar.
- A swinging body takes no step, no other action, no push-aside, no swap and is not woken. Death or collapse clears the record.
- `paid` is read by the row schema: a strike is paid `at_start`, every other sort `at_end`; the code takes no other price time. `stopped_by` is read by the action step and the wake.
- A landing asks only the target's state and the permission (`ignore_readiness="landing"` of `verify_attack_legality`).
- No area blow with a chosen place or a cast time exists in the game today, so none was built; the blow around a body stays instant.
- Not in this half: the seeded draw for two landings with exactly equal leftover (the lower number goes first, as before); the decision at once after a swing; the event of a swing landing on nobody; the hold's spread of shares; the seen swing; the sweep of old scenes.
- `swing_target_left` still reads the task's target: it is about a held swing waiting on readiness.

Step 2, unit tests to the new timing (no rule of play changed, no expected damage, reward, wear, order or permission changed, no test removed):
- `tests/helpers/swing.py` (new): `landed` (real start, then real landing) and `one_tick_swings` (the blow row's share set so a swing lasts one tick).
- `landed`, because they ask price, damage, reward or wear of a direct call: test_blow_choice (the reach-two skill), test_magic_attack_and_defence (`_strike`), test_skill_blow_shares_the_plain_blows_steps (the table and the defeat count), test_combat_actions_learning_wiring.
- One-tick swings, because they ask something other than the swing's time: test_combat_reward_hardening, test_rpg_core_recovery, test_terrain_mechanics_forced_scenarios, test_a_heal_earlier_in_the_tick_does_not_hide_a_killing_hit, test_blow_order_in_one_tick (the routed case), test_diagonal_melee_pair_strikes (asks when the pursuer gets into reach), test_action_routing_combat_loss_world_event, test_action_routing_withheld_action, test_held_attack_out_of_range, test_readiness_wait_writes_no_blocker.
- New tick: test_closing_bodies_meet, the two "a blow lands" cases run 17 ticks instead of 12 (a swing of 6 lands 5 ticks after its start). The controls still run 12.
- test_diagonal_melee_pair_strikes: the patched guard takes `(entity, ent_upd)` now.
- `src/engine/swing.py` is bound under `combat_resolution`; unbound files 300 -> 299.

Step 2, second half:
- After a swing, also a lost one, the striker is left with the task of a resolved blow (`ATTACK`/`SKILL` with its outcome), which wakes it to decide on the next tick (`interruption.swing_is_over`). A blow that killed leaves no task, as before.
- A swing that lands on nobody is the event `swing_lost` (CombatShaper) with its reason. `ActionUpdate.swing_end` carries it inside the tick; nothing new is saved. Ledger row ENTITY-004, `unscored_events` row.
- The load check of the engagement hold adds the difference of the swing lengths over the longest interval (`swing_spread`); 0 with today's data.
- Blows of one tick with exactly equal leftover: a keyed draw for striker, target and tick (`ORDER_PURPOSE` in `graze.py`) replaces the lower id. One old unit test that asked for id order now asks for the draw.
- Limit, not mended: the decision after a swing reads the hits from the body's record as it is. That record keeps only the last damaging hit, and the act test and target choice count it for 10 ticks, so on a swing longer than 10 ticks (a weakened body) a hit from its first ticks no longer counts as an act.

Step 3, the seen swing (sign, list, wake; section 3 of plan.md):
- `observed_acts.swinging_at` and `swings_begun_last_tick`; `hostile_acts_on` takes the swing; `interruption.swing_seen_wakes`; the scheduler collects the list once per tick; `busy_wakes.swing_seen`.
- Open, with rpg-planner: the striker that was no enemy. A hit reaches permission (`hostility.recently_fought`, and `is_engaged`) and present threat (`danger_reading.read_danger`, `struck and in reach`) at separate places, and a hit by a non-hostile from beyond the victim's reach is no present threat at all. Nothing was written at those readers. The ruled kernel scene (an archer that was no enemy) waits with it.

Step 3b (rpg-planner's rulings 8 to 10):
- A seen swing counts as a hit would (`observed_acts.attacking_me`; `hostility.swing_seen_at_me` for the permission, which needs the perception gate and so the state). One way only.
- `_stands_with` (combat.py) stays on the hit alone: its bodies are adjacent, not asked through the perception gate.
- A landing asks only the target's state (`SwingEnd.NOT_ALLOWED` is gone); a stun or freeze breaks off no swing.
- The left over of a landing is read at the current bar rate: if hunger or lost sleep changes the rate during a swing, the estimate is off by that difference times the ticks since the start (never below 0). Nothing new is saved.

## Test Summary
Last checks, on the finished code (d72f0a86a5; after them only one test file, a merge of main without game code, and ticket text changed):
- q1529, every game scene: 1,145 passed, 3 expected failures, 1 passed although marked as an expected failure.
- q1531, integration, simulation quality and refactor: 1,639 passed, one failed: `test_bravery_quartile_combat_rate_2x`, a known red of main.
- q1530, units (progression, combat, engine and the second half of the folders), architecture and static tests, the power score arena: 11,888 passed, five failed: all in `test_world_chronicle_route`, whose staged kills are read in the first ticks; its blows now land at once.
- q1542 on 8c11a140ab: that file and the tests that came with main, the bravery scene among them: 32 passed.
- The online integration run found one more file of this kind: in `test_lair_region_trauma_reachability` the cave's harmful ground killed the staged victim before the swing ended. The question there is which death counts, so its blow lands at once.
- The first half of the unit folders runs in CI.

Earlier rounds: the first full check (q1488 to q1490) found 98 scenes, 2 unit rows and 7 integration rows that expected a hit in the tick of the blow. Each was read: where the test asks about something else, its blows now land at once; where it asks about the blow, it lands a real swing. One of them (a spider and its prey) showed a real gap, filed as its own ticket.

## Files Changed
- config/simulation_quality/scoring_weights.yaml
- data/content/actions/action_rows.yaml
- data/content/progression/skills.yaml
- data/content/strategy/interruption_settings.yaml
- docs/event_ledger/entity.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- registries/mechanisms.yaml
- src/content/action_schema.py
- src/content/actions.py
- src/content/interruption_schema.py
- src/content/settings_schema.py
- src/content/skills.py
- src/core/action_record.py
- src/core/busy.py
- src/engine/access_audit/declarations.py
- src/engine/action_wake.py
- src/engine/blow_choice.py
- src/engine/blow_time.py
- src/engine/body_verdicts.py
- src/engine/combat.py
- src/engine/danger_reports.py
- src/engine/decision/danger_reading.py
- src/engine/domain/combat_actions.py
- src/engine/domain/skill_actions.py
- src/engine/engagement_candidates.py
- src/engine/engagement_hold.py
- src/engine/graze.py
- src/engine/hostility.py
- src/engine/interruption.py
- src/engine/legality.py
- src/engine/movement.py
- src/engine/observed_acts.py
- src/engine/perceived_neighbours.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/body_actions.py
- src/engine/pipeline_phases/interactions.py
- src/engine/pipeline_phases/movement.py
- src/engine/positioning.py
- src/engine/power_judgement.py
- src/engine/scheduler.py
- src/engine/swing.py
- src/engine/tactical.py
- src/engine/tactical_hold.py
- src/engine/tactical_threat.py
- src/observability/shapers/combat.py
- src/systems/world_systems/groups.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/conftest.py
- tests/helpers/swing.py
- tests/integration/observability/test_the_records_show_level_and_xp_through_the_real_kernel.py
- tests/integration/pipeline/test_combat_legality_matrix.py
- tests/integration/strategic/test_a_harvester_answers_a_foe_that_has_struck.py
- tests/mechanic_scenarios/test_a_blow_lands_at_the_end_of_its_swing_through_kernel.py
- tests/mechanic_scenarios/test_a_body_at_its_region_edge_flees_past_it.py
- tests/mechanic_scenarios/test_a_body_keeps_one_card_per_creature.py
- tests/mechanic_scenarios/test_a_body_killed_earlier_in_the_pass_takes_no_turn.py
- tests/mechanic_scenarios/test_a_body_picks_its_blow_before_every_blow.py
- tests/mechanic_scenarios/test_a_body_places_its_level_up_points_by_its_life.py
- tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py
- tests/mechanic_scenarios/test_a_body_that_grew_spirit_takes_less_from_a_fireball.py
- tests/mechanic_scenarios/test_a_defender_that_keeps_hitting_keeps_its_report.py
- tests/mechanic_scenarios/test_a_gifted_body_grows_faster_than_its_brother.py
- tests/mechanic_scenarios/test_a_hero_and_a_raider_wear_the_gear_of_their_role.py
- tests/mechanic_scenarios/test_a_hunter_whose_quarry_walks_off_goes_on.py
- tests/mechanic_scenarios/test_a_level_up_keeps_the_wounds.py
- tests/mechanic_scenarios/test_a_newborn_answers_for_its_own.py
- tests/mechanic_scenarios/test_a_placed_body_is_as_cautious_as_its_profile.py
- tests/mechanic_scenarios/test_a_skill_blow_counts_like_a_plain_blow_through_the_real_tick.py
- tests/mechanic_scenarios/test_a_skill_blow_takes_armour_through_the_real_tick.py
- tests/mechanic_scenarios/test_a_stranger_that_swings_is_answered_through_kernel.py
- tests/mechanic_scenarios/test_a_territorial_body_moves_its_home.py
- tests/mechanic_scenarios/test_a_wounded_archer_keeps_its_reach.py
- tests/mechanic_scenarios/test_act_proposal_effects_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_act_proposal_interaction_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_act_proposal_invalid_actor_row_e.py
- tests/mechanic_scenarios/test_an_answered_cry_is_kept_when_the_report_list_is_full.py
- tests/mechanic_scenarios/test_any_body_that_meets_a_skill_learns_it.py
- tests/mechanic_scenarios/test_bad_weather_keeps_an_adjacent_body_in_reach.py
- tests/mechanic_scenarios/test_bodies_of_one_kind_round_their_points_apart.py
- tests/mechanic_scenarios/test_combat_attributes_real_fight_outcome_value_differential.py
- tests/mechanic_scenarios/test_combat_death_trace_encounterability.py
- tests/mechanic_scenarios/test_combat_resolution_damage_value_differential.py
- tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py
- tests/mechanic_scenarios/test_each_kind_grows_at_its_own_pace.py
- tests/mechanic_scenarios/test_emotion_near_death_hardening.py
- tests/mechanic_scenarios/test_entity_death_authority_boundary.py
- tests/mechanic_scenarios/test_entity_role_level_up_branch_value_differential.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/mechanic_scenarios/test_evolution_xp_reward_value_differential.py
- tests/mechanic_scenarios/test_gathering_takes_the_rows_ticks.py
- tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py
- tests/mechanic_scenarios/test_magic_meets_spirit_not_armour_through_the_real_tick.py
- tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py
- tests/mechanic_scenarios/test_the_event_file_names_the_attacker.py
- tests/mechanic_scenarios/test_the_event_stream_shows_a_hit_that_a_heal_or_the_land_shares_its_tick_with.py
- tests/mechanic_scenarios/test_xp_without_a_level_does_not_refill_through_the_real_tick.py
- tests/unit/actions/test_action_routing_combat_loss_world_event.py
- tests/unit/actions/test_action_routing_withheld_action.py
- tests/unit/actions/test_held_attack_out_of_range.py
- tests/unit/actions/test_readiness_wait_writes_no_blocker.py
- tests/unit/api/test_world_chronicle_route.py
- tests/unit/combat/test_blow_choice.py
- tests/unit/combat/test_combat_reward_hardening.py
- tests/unit/combat/test_magic_attack_and_defence.py
- tests/unit/combat/test_rpg_core_recovery.py
- tests/unit/combat/test_skill_blow_shares_the_plain_blows_steps.py
- tests/unit/combat/test_swing_end_and_order.py
- tests/unit/combat/test_swing_lands.py
- tests/unit/combat/test_swing_leftover.py
- tests/unit/combat/test_swing_pieces.py
- tests/unit/combat/test_swing_seen.py
- tests/unit/combat/test_swing_start_and_landing.py
- tests/unit/combat/test_swing_stranger.py
- tests/unit/combat/test_terrain_mechanics_forced_scenarios.py
- tests/unit/engine/decision/test_flight_hold.py
- tests/unit/engine/test_a_heal_earlier_in_the_tick_does_not_hide_a_killing_hit.py
- tests/unit/engine/test_action_wake.py
- tests/unit/engine/test_blow_order_in_one_tick.py
- tests/unit/engine/test_closing_bodies_meet.py
- tests/unit/engine/test_combat_actions_learning_wiring.py
- tests/unit/engine/test_diagonal_melee_pair_strikes.py
- tests/unit/engine/test_power_judgement.py
- tests/unit/movement/test_mid_tick_hits_and_the_step.py
- tests/unit/movement/test_move_carries_clear_not_code.py
- tests/unit/progression/test_lifecycle.py
- tests/unit/progression/test_rpg_advancement.py
- tests/unit/resource/test_resource_v2_boundary.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py

## Completion Summary
A blow takes time: the striker stands still for half of the time between two blows, and the hit lands at the end, also on a target that has walked away. Only the striker's death or collapse ends it early; it is lost on a target that is dead or safe inside a building. A creature that sees a swing aimed at it may answer at once. Two blows in one tick go by what is left over in the bar, and a tie is drawn from the seed. A decided flight holds while the pursuer swings at the runner or has just hit it.

Left for later, each with its own ticket: a chaser loses a tick when it reaches its quarry (TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES); a hunter does not go to prey that dies some tiles away (TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED). Area spells stay instant until they get their own cast time.
