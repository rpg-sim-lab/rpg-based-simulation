---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN
artifact_type: investigation
date: 2026-12-30
tags: []
---

# Investigation

Read at 10f13be573 (contains main 0f495adc0). Source reading only; nothing was run.

## How flight is weighed today
- `src/core/decision_bids.py:194-210` (`answer_bids`): flight weight = caution x chance. `chance = max(0, 1 - flight_chance_lost_per_hit x hits)`, then 0 when `way_out` is False. The hits count only when there is somebody to strike.
- **The hits are blows already taken, not blows expected.** `src/engine/decision/decide.py:316-317` sums `FightOpponent.hits_since_fleeing` of living perceived opponents. So a fresh flight always starts at chance 1. (The brief for this plan called it "blows expected in flight"; the code says otherwise.)
- `decide.py:304-321` (`_body_inputs`): way out = some neighbour tile is free (`_can_step`) and `retreat_destination` gives a point; while an attacker on the body can be struck, that point must also be outside the attacker's reach.
- `decide.py:260` reads `chance == 0.0` as "no way out" and then gives the danger only to a threat that is on the body. A chance that reached 0 for another reason would switch this rule on too.
- Every reader of the bid goes through `_answers` (`decide`, `flee_bid`, `beats_keeping_away`), so the retreat goal, the engage goal and the tactical pass change together.
- `src/content/decision_settings.py` copies every field of `BidRules` from the record; `DecisionSettingsDefinition` (`src/content/schema.py:850`) must name the same fields.

## What gives the paces
- `src/engine/walking_clock.py:27-41`: `step_ticks(entity, tile_cost)` = kind x ground, at least 1 once load or a state counts, x load x held states. `own_pace(entity)` = `step_ticks(entity, 1.0)`. It reads the true load, so it may be asked only about the body itself.
- Kind row: `species.walk_ticks`. Human, goblin, elf, small plant eater 1.25; wolf, dragonkin 1.0; orc, dwarf 1.5; undead, troll 1.75; slime 2.0. Injured: x1.4 below 70% health until 80%.
- `src/engine/body_states.py:43` `held_pace(entity)`: the slowest held state's factor. It is what others can see of a slowed body. Load, health number and readiness are not visible.
- Whether the body sees the other now: `UncappedPerceived.gate[id]`, filled by `judge_power`, which `_read_threat` calls for every threat (`danger_reading.py:149-150`). A body that only struck from out of sight is in the set with gate False.

## The interval
- **No function returns 11 today.** `engagement_hold.longest_default_attack_interval()` returns 21: the same formula with the weakest recovery. `blow_choice._landing_tick` gives the wait from now, not a full interval. The formula is `ceil(ATTACK_READINESS_COST / (speed x recovery)) + 1`; at `DEFAULT_READINESS_SPEED` 10 and no weakness this is 11.
- The foe's own `readiness_speed`, hunger and sleep are hidden, so the ordinary speed is used.

## The size of a blow
- Felt: `combat.last_hit_attackers` with `last_hit_damages` (the shares of the last damaging hit). `_one_blow_from_death` reads the same pair, with no age limit.
- Not felt: the body has only its judgement of the foe's band (`DangerThreat.band_gap`). `harm_*` already turns the band gap into a 0 to 1 harm.
- `OpponentModel` keeps an estimated power and outcomes, no damage.

## The saved count `hits_since_fleeing`
Written in `pipeline_phases/fight_record.py`; its only reader is `_body_inputs`. It is in the digest when above 0 and in the checkpoint rules. Removing it moves the saved form (`REMOVED_FIELDS`, digest scheme v6 to the next).

## The two older questions of the ticket
- `retreat_destination` looks straight away from the foes (10 tiles, then 5, clamped into the world), then at the home centre. On the last row the clamped point is no farther than the body, so the answer is None though side tiles are free.
- `_can_step` refuses every occupied tile. Movement can push an occupant aside (`movement.py:270-289`, `_yield_update`) by priority, not by friendship.
- Both are about where a body can go, not how fast. Answering them needs the bid and `flight_from` to pick the same tile.

## Hazards
1. Health left carries the hits already taken. Keeping the count beside it would punish twice.
2. The way must not be the distance to the flight point: a run into a corner is shorter and would look safer.
3. Adding up all pursuers would make a body stand against a pack, since its chance to win does not fall with their number.
4. The chance steps at the injured line (paces) and at whole numbers of blows. The held action's head start of 15 and the 70/80% gap of the injured state damp this; no new memory is needed.
5. `broken_checks` compares at chance 1. Its lines stay true for a foe the body can outrun; with a lower chance a chosen fight or grudge can win against an equal or stronger foe. That is the wanted change.
6. The tuning-literal gate covers `src/engine/decision`: no new number there.
7. `test_decision_bids.py` lists the importers of the arithmetic, and `test_mechanism_registry_completeness_check.py` counts unbound files.

## Tests whose outcome may change
"Will" follows from the arithmetic; "may" needs the run.

Unit, will change (they state the old rule or its field):
- `tests/unit/core/test_decision_bids.py`: guard rows by counted hits, two-bands row, "ignored when there is nobody to strike", the importer list
- `tests/unit/tactical/test_no_strike_on_sight_and_the_lethal_blow.py` row 5
- `tests/unit/engine/decision/test_two_enemies.py::test_with_no_defence_strike_counted_hits_do_not_lower_the_chance_to_get_away`
- `tests/unit/tools/test_mechanism_registry_completeness_check.py` if the new file is not bound

Unit, may change:
- `tests/unit/tactical/`: `test_low_hp_retreat_gate.py`, `test_starving_hit_left_behind.py`, `test_surv07_precedence_grid.py`, `test_attacker_outranks_group_target.py`, other rows of the lethal-blow file
- `tests/unit/engine/decision/`: `test_decide.py`, `test_flight_hold.py`, `test_goal_layer.py`, `test_held_action_through_the_pass.py`, `test_near_when_weighed.py`, `test_switch.py`, `test_fight_wakes.py`, `test_meals_through_the_pass.py`, `test_strike_candidates.py`, `test_keep_away_follower.py`
- `tests/unit/ai/test_retreat_escalates_on_the_need_scale.py`, `tests/unit/engine/test_pressure_perception_consumers.py`, `tests/unit/combat/test_flight_uses_the_present_threat_test.py`, `tests/unit/combat/test_capability_driven_targeting.py`, `tests/unit/movement/test_a_flight_that_ended_well.py`

Scenes in `tests/mechanic_scenarios/`, most likely:
- `test_a_placed_body_is_as_cautious_as_its_profile.py`: at bravery 0.75, struck by an equal in a chosen fight, flight falls from 180 to about par or below the strike (about 0.66/0.85 of the danger plus 49). It is likely to stand; needs another bravery.
- `test_a_brave_body_losing_a_fight_turns_to_flight_once.py`: bravery 1; it must still turn at least once.
- `test_a_struck_animal_flees_or_turns_on_its_attacker_through_kernel.py`
- `test_a_child_starts_fewer_fights_through_kernel.py`
- `test_a_tie_is_enough_to_stand_for_ones_side.py`
- `test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py`
- `test_decided_flight_holds_and_resolved_goals_do_not_pull.py` (wolf over goblin, wolf over small plant eater)
- `test_a_badly_hurt_quarry_is_run_down.py` (a quarry that may now turn)
- `test_conflict04_fighter_holds_between_blows.py`, `test_combat_judgement_withdrawal.py`

Scenes, less likely: `test_a_body_at_its_region_edge_flees_past_it.py`, `test_a_hurt_body_between_regions_flees_the_threat.py`, `test_fleeing_body_decides_again_when_its_leg_ends.py`, `test_a_walk_ends_with_its_goal.py`, `test_a_hunter_whose_quarry_walks_off_goes_on.py`, `test_a_territorial_body_moves_its_home.py`, `test_a_world_with_no_town_sends_nobody_to_town.py`, `test_newborn_first_decision_through_the_kernel.py`, `test_hungry_wolf_meets_a_wounded_person.py`, `test_combat_engage_objective_kind_through_kernel.py`, `test_a_defender_that_keeps_hitting_keeps_its_report.py`, `test_leaving_a_fight_is_an_ordinary_step.py` (its last scene only).
Scenes that should not move: walled-in and cornered ones (`test_a_walled_in_body_fights_the_one_beside_it.py`, `test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py`), and `test_a_body_that_backs_off_keeps_its_course.py` while its wolf is only near. A red here is a finding, not a restaging.

Integration: `tests/integration/scenarios/test_combat_engagement_scenarios.py`, `test_decision_trace_scenarios.py`, `tests/integration/observability/test_starving_*`, `tests/integration/world/test_controlled_natural_path_newborn_in_a_group.py`. Pinned state hashes of worlds with fights move once.
