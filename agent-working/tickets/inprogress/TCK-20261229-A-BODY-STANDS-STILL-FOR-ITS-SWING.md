---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING

## Title
A blow takes a swing: the body stands still, and the hit lands at its end

## Status
INPROGRESS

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
Step 4 (head 6fcfa5a959, q1476): mypy passed; 4523 passed, 3 skipped, 1 xfailed, 1 failed (unit engine and combat; the swing and stranger scenes; the restaged scenes; the flight, leaving-a-fight and cornered scenes). The failure is the engage scene above.

Step 2, second half (head e06b3061d1):
- q1436: 4918 passed, 3 skipped, 1 failed, mypy 0 (unit combat, engine, movement, actions; architecture; the swing's scene). The failure is the tuning-literal gate: `src/engine/graze.py:ORDER_PURPOSE` (1) has no allowlist row and waits for rpg-planner's ruling.
- q1432 (bb80e28a84): unit observability, kernel, tools and tests/simulation_quality had no failure.
- The one-tick swing helper had no effect on tests that start a kernel (the kernel loads the catalog anew); it now replaces the swing's length, so those controls are real.

Scene files that count blow ticks (of 31 run; they pass with a swing of one tick, q1435, and are left for step 4):
- `test_a_hunter_whose_quarry_walks_off_goes_on.py`: 2 cases.
- `test_conflict04_fighter_holds_between_blows.py`: 2 cases.
- `test_a_body_picks_its_blow_before_every_blow.py`: 4 cases.
- `test_a_body_killed_earlier_in_the_pass_takes_no_turn.py`: 4 cases.
- `test_same_tick_kill_survives_victim_action.py`: 4 cases; `..._victim_also_has_an_attack_queued_...` also fails with one tick, see below.
- `test_a_skill_blow_counts_like_a_plain_blow_through_the_real_tick.py`: 30 cases.
- `test_combat_attributes_real_fight_outcome_value_differential.py`: 1 case.
- `test_a_defender_that_keeps_hitting_keeps_its_report.py`: 3 cases.

Step 3b, open for rpg-planner: `test_combat_engage_objective_kind_through_kernel.py::test_control_a_timid_body_that_breaks_off_leaves_the_foe_alone` fails with `[(19, 2)]`, also on 58a1d42f52, and passes with swings of one tick (q1458). It counts no blow ticks. Trace (q1459): body 1 starts a swing at tick 13 on body 2 beside it; body 2 flees at tick 15, is hit at tick 18 from 4 tiles off, and holds STRIKE on body 1 again at tick 20. Scene and code unchanged. The other red scenes of that run are the tick-counting ones listed above (2 cases of `conflict04_fighter_holds_between_blows`, 3 of `a_defender_that_keeps_hitting`).

One case is about order, not time: in the queued-attack case of the same-tick kill, both bars are full and the draw now lets the victim (the higher id) strike first. Its expectation is not changed; it needs a ruling.

Step 4 (run 7):
- Flight (rpg-planner's ruling 12): a flight holds while the pursuer is attacking the runner (`attacking_me`, 10-tick window), at any perceived distance; `_flight_holds`, chapter 04 one sentence. Red first on 12e83e5739 (q1463: 2 failed as expected).
- Engage scene, still red and unchanged. Trace (q1473) of the runner: t14, foe ENGAGED at 1 tile, band gap 0: FLEE 180.0 (weight 0.8, chance 0.77) against STRIKE 84.1 (weight 0.37, win 0.55). t19, after the hit, foe ENGAGED at 5 tiles (the flight holds now) but band gap +2 (judged two bands weaker): FLEE 131.4 + 15 head start (weight 1.04, chance 1.0) against STRIKE 180.0 (weight 1.42, win 2.2). Strike wins on the judged band, not on the flight hold.
- Restaged, one-tick swings (the question does not depend on a swing's length): `a_body_picks_its_blow` (which blow, when a skill has rested), `a_body_killed_earlier_in_the_pass` (who takes a turn after a kill in one pass), `a_skill_blow_counts_like_a_plain_blow` (what a landed blow counts for), `a_hunter_whose_quarry_walks_off` (what wakes the hunter), `combat_attributes_..._value_differential` (damage of one blow), `same_tick_kill_survives_victim_action` (what survives a kill in one pass; in its two queued-attack cases the killer also starts with more left over), `a_defender_that_keeps_hitting`, the two "comes back" rows (whether the report permits blows again; a swing under way when the attacker is placed away still lands on it).
- Restaged, more ticks: `conflict04_fighter_holds_between_blows`, two cases run 100 ticks instead of 70, so the held swing has landed. Same checks.
- Restaged, the under-half defender: the staged reset (task, plan) now also clears the swing under way. It is a question of ticks, not of the flight rule (no flight is held before it decides). Traces: with the leftover swing the guard decides at t405 and STRIKE 208.3 (motive 33) beats FLEE 200.0, so it stays (q1473); with one-tick swings it decides at t401, motive 0, STRIKE 173.7 against FLEE 200.0, and flees (q1474). For rpg-planner: in play, a guard hurt in mid swing may so stay in its fight.
- Divergence 2.353.

Run 9 (the older scene files; no game code changed):
- A module-scoped fixture `blows_land_at_once` in tests/conftest.py; 32 of the 33 files are restaged. Each file or test that lets blows land at once says why where it does not follow from its subject. The card, answered-cry scenes keep real swings with more ticks.
- Open, a fault in play, left red and unchanged: `test_a_territorial_body_moves_its_home.py::test_a_hungry_hunter_off_its_land_is_not_called_back_before_it_has_eaten[spider]`. Trace q1516: the spider starts its swing at tick 97, the prey walks on and dies at tick 107 ten tiles from it, and the spider never goes to the corpse, so the hunt ends in no meal. With one-tick swings the corpse lies beside it and it eats.
- For rpg-planner, seen while restaging and not traced further: (a) a gatherer leaves its work on a seen swing of a weak blow too; (b) a wounded goblin archer, after a wounding run with a real swing, keeps its distance with a full bar instead of shooting (q1511); (c) a hurt person fleeing a goblin never gets 5 tiles away once the goblin's first blow lands late (q1501).

Earlier:
Queued check on the step 1 head b6f01bb151 (job q1417): 8 failed, 8411 passed, 3 skipped, and one mypy error; their causes are fixed in step 2.

## Files Changed
src/content/{action_schema,actions,settings_schema,skills}.py; src/core/busy.py; src/engine/{blow_time,blow_choice,engagement_hold,combat,legality,body_verdicts,positioning,tactical,danger_reports}.py; src/systems/world_systems/groups.py; data/content/actions/action_rows.yaml; data/content/progression/skills.yaml (comment); tests/unit/combat/test_swing_pieces.py
Step 2, first half: src/engine/swing.py (new); src/core/busy.py; src/content/action_schema.py; src/engine/{action_wake,interruption,legality,movement,tactical_hold,perceived_neighbours,phase_graph}.py; src/engine/domain/{combat_actions,skill_actions}.py; src/engine/pipeline_phases/{actions,body_actions,interactions,movement}.py; src/engine/access_audit/declarations.py; data/content/actions/action_rows.yaml (comment); tests/unit/combat/test_swing_start_and_landing.py and tests/mechanic_scenarios/test_a_blow_lands_at_the_end_of_its_swing_through_kernel.py (new); tests/unit/tools/test_mechanism_registry_completeness_check.py (count 300); tests/architecture/tuning_literal_allowlist.yaml (one row follows a moved line)
Step 2, second half: src/core/action_record.py; src/engine/domain/combat_actions.py; src/engine/pipeline_phases/actions.py; src/engine/engagement_hold.py; src/engine/graze.py; src/observability/shapers/combat.py; config/simulation_quality/scoring_weights.yaml; docs/event_ledger/entity.yaml; docs/mechanics/02_combat_laws.md; tests/unit/combat/test_swing_end_and_order.py (new); tests/unit/engine/test_blow_order_in_one_tick.py; tests/helpers/swing.py; tests/mechanic_scenarios/test_a_blow_lands_at_the_end_of_its_swing_through_kernel.py
Step 4: src/engine/decision/danger_reading.py; docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md; tests/unit/engine/decision/test_flight_hold.py; the eight restaged scene files in tests/mechanic_scenarios

**The engage scene (planner, after run 7).** Trace q1480: the runner looks ahead, so at 3 tiles it no longer perceives its pursuer and judges it by its kind (band 0 for a human) instead of the band it had seen (2). Its blow then lands, the runner finds itself two bands stronger and turns. Repair: a fresh hit (the 10 ticks of `attacked_me_recently`) counts like sight for the band of a foe it has met; wounds and company stay unread. A foe that has not hit it is still judged by its kind once out of sight; that belongs to TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE.

## Completion Summary
