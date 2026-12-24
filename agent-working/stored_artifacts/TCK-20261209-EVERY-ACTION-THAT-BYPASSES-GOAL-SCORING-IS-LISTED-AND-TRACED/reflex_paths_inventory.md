---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED
artifact_type: investigation
date: 2026-12-09
tags: [cognition]
---

> Stored on 2026-12-24 by rpg-planner. The ticket closed without this file, though ch04 and the goal choice trace contract cite it. The body below is `reflex_paths_v2.md` (sha256 bf53b238591cf225c889d2108245d7611ae695b17bbd1b3b979b0dde8ac9b190), unchanged. It was read on dbc85699c (2026-12-09), so line numbers have moved, and the "no row is traced" statements describe the time before this ticket's own change. The re-run planned for the ticket's close was not found.

# Reflex paths inventory v2 (read-only; nothing run, nothing changed; v1 kept unchanged beside it)

Ticket: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED (ticket text read at rpg-planner branch rpg-planner-tickets-11 @ 846c79296).
Base read: origin/main dbc85699ceb132ec09419a4c82fc621041d3d949, via `git show` / `git grep` on that commit only (no checkout, no python, no pytest).
Label for every row: **inspected** (source read; no row was executed). Paths are `src/...`; `tactical.py` = `src/engine/tactical.py` (TacticalDecisionSystem.evaluate_entity_intent, l.211-814).
"Same for every kind?" answers: ALL = one code path and one value for every body; PROP = same code, but the gate reads a per-body property or per-kind data (named); KIND = branch differs by role/kind.
"Traced" = recorded today by the decision trace (src/observability/cognition/*, src/core/active_goal_choice_trace.py). Result for the whole table: see section D. Short version: NO row is traced. The goal-choice trace is written only from the tier-5 goal competition (goal_choice_trace_writer.write_competition) and the decision trace only from the adventure route scorer (decision_trace_writer.py l.6-10).

## A. Order of the tactical pass (what runs before and after)

evaluate_entity_intent order, first return wins. Row ids below follow this order.

1. l.225 legality guard (empty update) -> 2. l.231 collapse -> 3. l.234 goal hysteresis -> 4. l.250-265 context + appraisal (no action) -> 5. panic flee l.273 -> 6. leash l.288 -> 7. safety-pressure retreat l.313 -> 8. avoid l.328 -> 9. in_place_survival l.331 -> 10. need_first path l.335 -> 11. no-hostile branch l.342 (objective, guard, regroup) -> 12. target selection l.387-448 (no action) -> 13. stalemate break l.473 -> 14. notice-unengaged-hostile l.482 -> 15. cover / low-HP retreat l.516 -> 16. bracketing l.558 -> 17. guarding l.580 -> 18. intercept l.622 -> 19. chokepoint hold l.635 -> 20. kiting l.650 -> 21. attack/skill l.714 or held swing l.778 / pursuit l.785.
Goal scoring itself (src/ai/goals -> StrategicIntelligenceSystem) runs in a different pass (strategic cadence); the tactical pass reads its result (current project and objective) and may override or replace it as below.

## B. Tactical pass rows (src/engine/tactical.py and its helper modules)

Constant column: C = code constant, D = data file / catalog, P = per-body property.

| id | file:line, function | action it sets | fixed position | gate conditions and constants (kind C/D/P, value) | same for every kind? | traced today |
|---|---|---|---|---|---|---|
| R00 | tactical.py:225 `LegalityServiceV2.verify_action_legality(entity,"TACTICAL_EVAL")` | empty update (no action, keeps old task) | first | legality (not a goal; a veto) | ALL | no |
| R01 | tactical.py:231-232 -> sleep_debt.py:67 `collapse_update` | task ENTITY_ACT {action SLEEP, collapse True}; nav target cleared, mode HOLD | after R00, before hysteresis and everything else | `must_collapse(sleep_debt)`: sleep_debt >= 98.0 (`SLEEP_DEBT.collapse_line`, C, sleep_debt.py:34) | PROP (sleep_debt accrues per kind, `need_rates`) | no |
| R02 | tactical.py:234-248 (goal hysteresis) | re-emits the held task with `stale_ticks`+1 (work_kind and payload kept) | after R01, before context/appraisal | project.lock_until_tick > tick (the lock is set by the strategic pass; the goal trace doc says "lock t+10"); held `target_id` still perceived (`perceives`, `_held_target_in_view` l.79) | ALL | no |
| R03 | tactical.py:273-285 panic flee, `flight_weighs_free_swing(..., PANIC_RETREAT)` | nav target = `retreat_destination` (or own tile), mode RETREAT; task ENTITY_MOVE reason PANIC_RETREAT | after appraisal, before leash | `emotion.is_fleeing` = panic > `FLEE_PANIC_THRESHOLD` 0.4 (C, cognition.py:72) where panic = regional dread (max `REGIONAL_DREAD_MAX` 0.3, C, cognition.py:77) + grudge/nemesis terms (0.3 factor, grudge>0.5 cut, C inline l.119-125) + hp<10% 0.8 / <20% 0.5 / <40% 0.2 (C inline l.129-134) + 0.3 if hostiles > 2x allies (C l.149) - bravery x 0.3 (bravery P, personality; the 0.3 is C); AND `present_threats` non-empty (R-terms: WOUNDED_HP_RATIO 0.7, ADJACENT_DISTANCE 1.0, THREAT_RANGE 4.0, OUTMATCH_RATIO 1.5, all C, tactical_threat.py:35-41; TARGETED/CLOSING window `closing_recent_ticks` D, data/content/strategy/engagement_settings.yaml, `ATTACKED_RECENTLY_WINDOW_TICKS` 10 C, l.143); AND `_panic_holds` (HUNGER_LINE 95 / SLEEP_LINE 98, C, need_lines) AND (a destination exists, or a tactical hostile exists and the need does not yield `_panic_yields_to_need`); destination step `RETREAT_STEP` 10.0 (C, tactical_destinations.py:30, halved on suppression) | PROP (bravery, perceived relation per species) but the numbers are the same code for every kind | no |
| R04 | tactical.py:288-289 -> tactical_hold.py:71 `leash_return_update`, `flight_weighs_free_swing(..., LEASH_RETURN)` | nav target = home_position, mode RETREAT; task ENTITY_MOVE reason LEASH_RETURN | after R03, before pressure resolve | (not engaged and beyond leash radius) or `should_give_up_chase`: dist > leash_radius x `LEASH_CHASE_MULTIPLIER` 1.5 (C, rpg_depth.py:178) or `chase_ticks >= max_chase_ticks` (P); needs `leash_radius > 0` and `home_position` (P: set per kind: archetype_factory.py:241, world_systems/generator.py:178/209/237 give 10.0/10.0/8.0; the compiler leaves leash_radius 0, compiler.py:785); home tile through `propose_target` | PROP (only bodies with leash_radius > 0) | no (but event_shapers.py:157 turns a LEASH_RETURN task reason into a `combat_engagement_ended` event, not a decision-trace record) |
| R05 | tactical.py:313-326, `safety_retreat_warranted`, `flight_weighs_free_swing(..., SAFETY_PRESSURE_RETREAT)` | nav target = `retreat_destination` or own tile, RETREAT; task ENTITY_MOVE reason SAFETY_PRESSURE_RETREAT; project suspended (`strat_up`) | after leash, resolved pressures and need_first computed | `safety_pressure` > `CAUTIOUS_SAFETY_PRESSURE` 0.75 (C, tactical_threat.py:30) where safety_pressure = max(need-profile, drive-profile) `safety` level (D, catalog need/drive profiles via `pressure_resolver.py:120-133`; 0 with no profile); AND `present_threat_terms` non-empty (same terms as R03); this row does not read `need_first` (computed at l.307): the safety retreat beats a pressing need whatever the need level (fixed order). INPUT TO THE COGNITION REWORK, no change now (rpg-planner ruling) | PROP (profile data per kind) | no |
| R06 | tactical.py:328-329 -> tactical_avoid.py:65 `avoid_what_can_eat_me`, `flight_weighs_free_swing(..., FLEE_THREAT)` | THREATENING: nav to away tile (or own tile) RETREAT, task ENTITY_MOVE reason FLEE_THREAT; WARY within `WARY_DISTANCE`: reason KEEP_DISTANCE (not routed through the guard when it returns from the same call; the guard only weighs reasons in FLIGHT_REASONS) | after R05, before in-place survival | no attack target (`hood.hostiles` empty); classification by `hostility.relation` (per species relation data); `WARY_DISTANCE` 5 (C, appraisal.py:32); `RETREAT_STEP` 10.0 (C) | PROP (relation per species/faction) | no |
| R07a | tactical.py:331-333 -> tactical_rest.py:66 `rest_in_place_update` | nav cleared; task ENTITY_ACT {action REST, reason REST_IN_PLACE} | after R06 | active FATIGUE project; sleep_debt >= `REST_MIN_SLEEP_DEBT` 20.0 (C, tactical_rest.py:35); not `in_danger` (`present_threat_terms`, same terms as R03); no bed in reach (`service_tile` BED_KINDS inn/home, C l.32) and `arrival_fraction(...) >= ESCALATION_FULL` 0.85 (C, need_pull.py:32) at SLEEP_LINE 98 (C); `need_rates(entity)` per kind (D/P) | PROP (rates per kind) | no |
| R07b | same -> tactical_rest.py:94 `eat_carried_update` | nav cleared; task ENTITY_ACT {action EAT, reason EAT_CARRIED} | after R07a | hunger >= `EAT_CARRIED_MIN_HUNGER` 40.0 (C, tactical_rest.py:91); a carried stack with `food_hunger_recovery` > 0 the body `can_eat_item` (diet per kind, D); not `in_danger` | PROP (diet) | no |
| R07c | same -> tactical_rest.py:110 `eat_at_corpse_in_place_update` | nav cleared; task ENTITY_ACT {action EAT, reason EAT_AT_CORPSE, corpse_id} | after R07b | hunger >= 40.0 (same constant); corpse within `CARCASS_NEAR` (= `EAT_AT_CORPSE_REACH`, core_actions, C); diet allows an item; corpse not of own species; not `in_danger` | PROP | no |
| R08 | tactical.py:335-340 `need_first` branch (`_need_path_first` l.157) | (a) `pursue_objective` for a need project, else (b) an idle update (only `strat_up`) = no action, "waits for the brain" | after R07, before the no-hostile branch | hostiles in sight AND `entity_need_is_pressing` (hunger >= 0.6 x 95 or sleep_debt >= 0.6 x 98; `ESCALATION_ONSET` 0.6 C, need_pull.py:31) AND no hostile acts on the body (`need_yields`: closed distance within `closing_recent_ticks` D, or hit within `NEED_WAKE_CADENCE` 10 ticks); hunt exemption: prey in sight (`Relation.PREDATION`) and hunger pressing | PROP (relation, rates) | no |
| R09 | tactical.py:342-344 -> tactical_objective.py:137 `pursue_objective` (also reached from R08) | objective walk/act: see R09a-R09f | after R08; only with no hostile in sight | current project + objective exist; objective kind | ALL | no |
| R09a | tactical_objective.py:51 `_walk_to` (called from l.77, l.119) | nav target, mode WANDER; no task (idle) | inside R09 | arrival test `has_arrived`; target through `propose_target` (destination suppression, F2) | ALL | no |
| R09b | tactical_objective.py:79-83 | task ENTITY_ACT {action INTERACT, target_id node}; interaction progress +1 | inside R09, on arrival at a resource node | node id resolved by `_resolve_target_position` (tactical.py:817) | ALL | no |
| R09c | tactical_objective.py:84-85 -> building_arrival.py:101 `building_arrival_update` | hunger: `_act` SELL / EAT / WORK, or `_end_project`; fatigue: REST, or end project WAY_CLOSED | inside R09, on arrival at a building | `HUNGER_NEED_FLOOR` 20.0 (C, building_arrival.py:43); service admission (`admits`, `SERVICE_KINDS`); `shift_startable`; `held_work_is_threatened`; `meal_in_reach` | PROP (diet, admission by body) | no |
| R09d | tactical_objective.py:86-90 | ends a SEEK_WORK hunger project (ABANDONED, WAY_CLOSED) | inside R09 | target == `SEEK_WORK_TARGET_ID` | ALL | no |
| R09e | tactical_objective.py:92 -> tactical_avoid.py:84 `eat_at_hunger_corpse` | task ENTITY_ACT {EAT, EAT_AT_CORPSE, corpse_id} | inside R09, on arrival | hunger project, corpse id in objective | PROP (diet gate is in the action) | no |
| R09f | tactical_objective.py:109-124 `_other_objective_step` -> `ObjectiveIntentResolver` + `ActionIntentAdapter.execute` (action_intent.py:133-200) | MOVE_TO (nav) or router action (SLEEP, REPAIR, INTERACT, ATTACK, ASK_INFORMATION...) | inside R09 for every other objective kind | requirements check; kind mapping in action_intent.py:148-157 | ALL | no (ActionIntentAdapter keeps its own `IntentTrace` list `cls._traces`, an in-memory per-intent trace, not the decision trace) |
| R09g | tactical_objective.py:153-156 `_fatigue_arrival_waits` | idle update (no dispatch), project stays | inside R09 | hostiles in sight, fatigue project, arrived, bed would not lodge, `in_danger` | ALL | no |
| R10 | tactical.py:347-367 | nav GUARD to `find_guard_position`; task ENTITY_MOVE reason CONTRACT_OBLIGATION_GUARD | in the no-hostile branch, after R09 returns None | group leader alive and interacting (`action == INTERACT`); role in (VANGUARD, PROTECTOR) (P) | KIND (role) | no |
| R11 | tactical.py:369-383 | nav to group anchor, mode REGROUP; task ENTITY_MOVE reason REGROUP | after R10 | `dist_sq > group.cohesion_radius**2` (group data P) | KIND (grouped bodies) | no |
| R12 | tactical.py:473-479 -> tactical_hold.py:61 `stalemate_break_update` | nav WANDER to `wander_destination`; task ENTITY_MOVE reason STALEMATE_BREAK | after target selection, before notice | `stale_ticks > 10` (C, inline l.473), +5 per revisited position (C l.466), 4 recent positions kept (C l.468), not adjacent; `WANDER_RADIUS` 5.0 (C, tactical_destinations.py:32) | ALL | no (event_shapers.py:157 emits an event) |
| R13 | tactical.py:482-484 -> tactical_hold.py:87 `notice_unengaged_hostile`, `flight_weighs_free_swing(..., AVOID_HOSTILE)` | posture ignore: re-emit walk (KEEP_WALKING); watch: HOLD wait (WATCH_HOSTILE); avoid: RETREAT step (AVOID_HOSTILE) or HOLD (AVOID_NO_ROUTE) | after R12, before cover/retreat | target orthogonally adjacent and not engaged; `identity.properties["last_combat_posture"]` for that target (P, written by the combat-posture assessment, which is its own decision); the scheduler also wakes the brain for this (scheduler.py `ADJACENCY_WAKE_COOLDOWN` 2, C, l.19) | PROP (posture is per body) | no |
| R14 | tactical.py:516-534 | nav REPOSITION to `find_nearest_cover`; task ENTITY_MOVE reason SEEK_COVER | after R13 | role == SKIRMISHER or hp% < 0.4 + scar bump (0.01 per scar point, cap 0.10; C l.53-54) or wound distress >= `WOUND_DISTRESS_COVER_THRESHOLD` 9.0 (C l.44); a hostile with `combat.range > 2` (C inline) | KIND (role, wounds) | no |
| R15 | tactical.py:539-555 `flight_weighs_free_swing(..., LOW_HP_RETREAT)` | nav RETREAT away; task reason PANIC_RETREAT (same reason as R03; site label differs); with nowhere to go: hold on own tile in RETREAT, no task | after R14 (inside the same gate) | hp% < 0.15 (C inline) and the R14 gate | PROP (hp) | no |
| R16 | tactical.py:558-576 | nav REPOSITION to `get_bracketing_position`; task reason BRACKETING | after R15 | role VANGUARD, group, an ally already targets the same target, tile walkable | KIND | no |
| R17 | tactical.py:580-619 | nav GUARD to `find_guard_position`; task reason GUARDING_ALLY | after R16 | role PROTECTOR, group; leader hp% < 0.8 or interacting or distress >= `PROTECTOR_GUARD_DISTRESS_THRESHOLD` 5.0 (C l.49), other ally hp% < 0.7 (C inline) | KIND | no |
| R18 | tactical.py:622-633 | nav INTERCEPT to `find_intercept_position`; task reason INTERCEPTING | after R17 | `dist_to_target > 3` (C inline) and the target has a nav target | ALL | no |
| R19 | tactical.py:635-648 | nav HOLD, target cleared; task ENTITY_ACT {HOLD, HOLD_CHOKEPOINT} | after R18 | role VANGUARD, `dist_to_target <= 5` (C inline), standing on a chokepoint, target beyond own range | KIND | no |
| R20 | tactical.py:650-698 | KITING: nav RETREAT to a kite tile, task reason KITING; blocked kite: PURSUE, reason PURSUIT_BLOCKED_KITE | after R19 | role SKIRMISHER and `dist < combat.range`; kite_dist 2 / 6 / 4 by action style (C inline l.656) + 2 for SKIRMISHER (C l.660); 70/30 blend with group anchor (C l.669-670) | KIND (role) + PROP (action style) | no |
| R21 | tactical.py:714-775 | task ENTITY_ACT {ATTACK} or {SKILL, skill_id}; nav cleared | after R20 | attack legal (`verify_attack_legality`); skill = highest power usable by range/cost/cooldown (`pick_highest_power_skill`, tie by id) | ALL (skills per body) | no |
| R22 | tactical.py:777-783 -> tactical_hold.py:28 `held_swing_update` | task ENTITY_ACT {ATTACK, reason HOLD_BETWEEN_BLOWS} | after R21's legal branch fails | target adjacent, readiness < 100.0 (C), legal with the readiness bypass | ALL | no |
| R23 | tactical.py:784-814 | nav PURSUE to target (VANGUARD capped at 1.5 x `cohesion_radius` from anchor); task ENTITY_MOVE (no reason key; payload target_id) | last | `propose_target` not suppressed | ALL | no |
| R24 | tactical_flight_guard.py:55 `flight_weighs_free_swing` (sites l.278, 289, 318, 329, 484, 548 of tactical.py; labels in `FlightSite` l.28) | may REPLACE a flight update with ATTACK (ENTITY_ACT, target = felt attacker), or HOLD_BETWEEN_BLOWS, or a hold on own tile in RETREAT with no task | wraps R03/R04/R05/R06/R13/R15 results after they are built | `_flight_reason` in `MovementCandidateSelector.FLIGHT_REASONS`; not evasive (`is_evasive_flight`: RETREAT and action style == 2); `felt_lethal_attacker`: sum of last-hit shares from engaged living attackers >= hp (felt_swing.py:38); ATTACK needs `combat.readiness >= 100.0` (C) and attack legality | PROP (action style, last-hit record) | no |

## C. Writers outside evaluate_entity_intent

| id | file:line, function | action | fixed position | gates and constants | same for every kind? | traced today |
|---|---|---|---|---|---|---|
| X01 | engine/domain/cognition.py:32 `execute_brain` (called from executor.py:172 and worker_logic.py:48 for work_kind ENTITY_BRAIN) | decides whether the tactical pass runs at all: early-outs with an empty update when no project, idle task, no neighbours, not a cadence tick and not forced (l.53-54, 61-62) | before R00 | `SystemCadence().strategic_intelligence` cadence (C default, cadence.py); role of the empty update: a quiet tick, no action change | ALL | no |
| X02 | engine/domain/cognition.py:78 -> lodging.py:286 `suppress_stayer_movement` | removes movement from the tactical update of a lodger whose rest goes on | after the whole tactical pass | lodged stayer condition (lodging rules, C/D) | PROP (lodged bodies) | no |
| X03 | engine/scheduler.py:81-159 (`_is_need_woken`, `_is_woken`, `_critical_item`) | no task write; it decides who gets the brain: wakes a held mover for pressing hunger/sleep (`need_is_pressing`, `NEED_WAKE_CADENCE` 10, C), a held shift under threat (`held_work_is_threatened`), an adjacent unengaged hostile (`ADJACENCY_WAKE_COOLDOWN` 2, C, l.19); a held ENTITY_ACT/ENTITY_MOVE with a non-empty payload runs NO brain | before X01 | as listed; readiness < 100.0 gate for non-brain work (l.154, C) | PROP | no |
| X04 | engine/executor.py:151-152 `_entity_move_updates`, engine/worker_logic.py:33 `reaffirm_move_update`; engine/candidate_selector.py:326-335 `tracked_move_completion_update` | a held ENTITY_MOVE is re-emitted every tick (target re-resolved live for pursuit); a finished tracked combat move ends as idle ENTITY_ACT {} and cleared target | after scheduler, no brain | tracked kinds by (mode, reason): pursuit, intercept, bracketing, kiting, guard_obligation, guard_ally (candidate_selector.py:301-323) | ALL | no |
| X05 | strategy/destination_suppression.py:126 `suppressed_move_end`, :113 `ObjectiveDestinationSuppressed` | a move whose target is suppressed ends typed (idle ENTITY_ACT {}, target cleared) / an empty update that blocks fall-through | at each `propose_target` site and in the executor | give-up records and active navigation experience (F2, divergence 2.220) | ALL | no |
| X06 | systems/strategic_systems/intelligence.py:517-566 (the hoisted "Redirection (Bridge to Navigation)") | writes nav target outside goal scoring: l.526-537 material-blocker lead tile; l.539-558 the active objective's `target_position` (skipped for entity-typed objectives); l.560-566 town fallback, nav REGROUP via `regroup_to_town_update` when it carries items and is off (0,0); l.519 clears a target at a suppressed anchor | after goal competition in the strategic pass | `destination_open` (F2 suppression); inventory items > 0 | ALL | no (the goal-choice trace is written by the competition, not by this block) |
| X07 | engine/pipeline_phases/actions.py:61 `_survival_action_ends`, l.87 `_hold_in_place`, l.93 `_hold_ends_with_task`, l.358-383 | writes the task END and outcome annotation (payload {} on completion, `outcome`/`reason` on failure; collapse hold ends with sleep: HOLD -> WANDER) | action routing phase, after the brain | EAT/REST/SLEEP/SELL/WORK complete on success, SLEEP until `is_rested_enough` (debt < `wake_line` ~59, C, sleep_debt.py:35); unrecoverable failure reasons end a held task (l.119-137) | ALL | no |
| X08 | engine/movement.py:384-393 `_held_by_felt_lethal_swing` | holds a step (failure reason FELT_LETHAL_FREE_SWING) instead of leaving melee; mode speed multipliers l.376-380 (PURSUE 1.2, RETREAT 1.5, WANDER 0.5, REPOSITION 1.1, REGROUP 1.0, GUARD 1.0, HOLD 0.0, C) | movement phase, after the decision | `felt_lethal_attacker`; evasive flight exempt | PROP | no |
| X09 | engine/lodging.py:225-233 `_drop claim tick` / :241 `_refused` | drops a walk target in the claim tick; a refused bed claim ends the REST task (idle) and the fatigue project WAY_CLOSED | occupancy/lodging phase | bed availability and payment (lodging law) | ALL | no |
| X10 | domains/progression/resolver.py:48-102 (BLACKSMITH_REPAIR, BLACKSMITH_CRAFT, ASK_INFORMATION tasks) | writes tasks directly from a conversion decision | ProgressionConversionPhase (phase.py:23) | gated by `ENABLE_PROGRESSION_EVOLUTION` OFF (resolver.py:85, DEV-003): dormant | ALL | no |
| X11 | engine/domain/cognition_extras.py (`InformationNeedDetector`) via cognition.py:74,83 | proposes an INFORMATION_SEEKING project update (strategic, not a task) only when the tactical pass returned none | after the tactical pass | detector gates | ALL | no |

## D. Trace coverage (checked, not assumed)

- `src/core/active_goal_choice_trace.py` holds only the run-scoped writer slot and `TIER5_WINNER_UTILITY_FLOOR` 20.0.
- `goal_choice_trace.py` records a `GoalChoiceRecord` per tier-5 goal competition: candidates, outcome enum WINNER/LOWER_RANK/BELOW_FLOOR/NO_TARGET. No field for a reflex, a tactical return or a task reason.
- `decision_trace_writer.py` records scored adventure routes (called from `AdventureGoalScorer.score()`); it does not touch `execute_brain`.
- `git grep` of PANIC_RETREAT, REST_IN_PLACE, EAT_CARRIED, EAT_AT_CORPSE, LEASH_RETURN, FLEE_THREAT, KEEP_DISTANCE, SAFETY_PRESSURE_RETREAT, AVOID_HOSTILE, WATCH_HOSTILE, HOLD_BETWEEN_BLOWS, STALEMATE_BREAK, collapse inside `src/observability` and `src/core/active_goal_choice_trace.py` finds one hit: `observability/event_shapers.py:157` (LEASH_RETURN and STALEMATE_BREAK become a `combat_engagement_ended` / PURSUIT_ABANDONED event). That is a combat event, not a decision-trace record, and it covers 2 of the ~25 reasons.
- The task payload `reason` is stored on the entity (`entity.task.payload`) and annotated with `outcome` by actions.py:358-383, so a state snapshot shows the LAST reason; no history, no gate inputs. `vitals.py:248` records the deliberate verdict that no task-write event exists.
- `cognition/recorder.py` snapshots on PROJECT_CHANGED / OBJECTIVE_CHANGED / OVERLOAD / BLOCKER / LEAD / CONCERN changes only (l.96-109); a reflex that does not change those is invisible to it.

## E. Search method (re-runnable at close; every command on dbc85699c, `R=dbc85699ceb132ec09419a4c82fc621041d3d949`)

1. `search_docs`: "tactical reflex paths bypass goal scoring panic flee leash retreat avoid in_place_survival_update" (hits: tactical_contract.md section 4, divergence 2.139, 2.156, Bible 04 standing-needs section). `graphify query "tactical reflex evaluate_entity_intent"` (graph found TacticalDecisionSystem.evaluate_entity_intent at tactical.py L157 in the graph snapshot, which is older than dbc85699c; line numbers in this file come from `git show`, not the graph).
2. Read in full via `git show $R:<path> | cat -n`: src/engine/tactical.py, tactical_rest.py, tactical_avoid.py, tactical_hold.py, tactical_objective.py, tactical_flight_guard.py, tactical_threat.py, building_arrival.py, need_pull.py, sleep_debt.py, felt_swing.py, engagement_hold.py (head), domain/cognition.py, pipeline_phases/actions.py (l.60-260), plus excerpts of cognition.py (panic), rpg_depth.py (leash), movement.py, scheduler.py, lodging.py, candidate_selector.py, executor.py, worker_logic.py, intent/action_intent.py, destination_suppression.py, strategic_systems/intelligence.py l.495-575, redirection.py, progression/resolver.py, observability trace modules.
3. Sweep greps (rerun and diff against the table at close):
   - `git grep -n -E "work_kind_set|TaskUpdate\(" $R -- src` (every task writer);
   - `git grep -n -E "NavigationUpdate\(" $R -- src` (every nav writer; the `failure_reason=` ones are outcome annotations, not decisions);
   - `git grep -n -E "task=(replace|TaskUpdate|upd|.*task)|payload_set=|\.task\.merge" $R -- src`;
   - `git grep -n -E "flight_weighs_free_swing" $R -- src`;
   - `git grep -n -E "evaluate_entity_intent|execute_brain" $R -- src`;
   - the reflex-word grep of section D over `src/observability`;
   - `git grep -n -E "leash_radius *(=|:)|leash_radius=" $R -- src data`.
4. Closing check to add at plan time: a grep for `reason` strings in `payload_set` (e.g. `git grep -n -E '"reason": *"[A-Z_]+"' $R -- src/engine`) compared with the enum the trace will carry.

## F. Reasons that the decision pass writes (the reflex enum candidates)

PANIC_RETREAT (R03 and R15 share it), LEASH_RETURN, SAFETY_PRESSURE_RETREAT, FLEE_THREAT, KEEP_DISTANCE, REST_IN_PLACE, EAT_CARRIED, EAT_AT_CORPSE, CONTRACT_OBLIGATION_GUARD, REGROUP, STALEMATE_BREAK, KEEP_WALKING, WATCH_HOSTILE, AVOID_HOSTILE (R13 and R06's guard site label), AVOID_NO_ROUTE, SEEK_COVER, BRACKETING, GUARDING_ALLY, INTERCEPTING, HOLD_CHOKEPOINT, KITING, PURSUIT_BLOCKED_KITE, HOLD_BETWEEN_BLOWS; plus the unlabelled ones with no `reason`: collapse (payload key `collapse`), hysteresis re-emit, objective walk/act, ATTACK/SKILL, pursuit, the need_first idle return, the empty returns.
`FlightSite` (tactical_flight_guard.py:28) is a different label set (6 values, "never stored in state"): PANIC_RETREAT, SAFETY_PRESSURE_RETREAT, LOW_HP_RETREAT, LEASH_RETURN, AVOID_HOSTILE, FLEE_THREAT. Two reflexes share the stored reason PANIC_RETREAT while having different sites (R03 vs R15), and R06's KEEP_DISTANCE goes through `flight_weighs_free_swing` with site FLEE_THREAT.

## G. Not sure about (for you to rule on, or for me to check on request)

- U1. The graph answer (tactical.py L157) and the file line (l.211) differ because graphify-out is older than dbc85699c; I used the git lines. Re-check lines at plan time (S2a may land first).
- U2. I did not read `PositioningService` (find_guard_position, find_nearest_cover, find_intercept_position, get_bracketing_position, identify_chokepoints) or `retreat_destination`'s region logic beyond its constants; they may carry more constants (R10, R14, R16-R19). Say if you want them in v2.
- U3. R05: need_first is computed at l.307 but the safety retreat (l.313) is not gated by it; a pressing-need body with a cautious profile and a present threat still flees before the need path. That matches AGENCY-07 and LAW P ("flight keeps present_threat_to") as I read the comments, but I did not test it.
- U4. `closing_recent_ticks` is data (engagement_settings.yaml) but I did not open the file for its value; also `need_rates` per kind and `can_eat_item` diet data: named, not valued. Values not read: `STARVING_LINE` 95.0 and `SLEEP_LINE` 98.0 (the code comments say 95 and 98; src/core/need_lines.py not opened).
- U5. `strategic_systems/redirection.py` (StrategicRedirectionSystem, older copy of X06): the same logic was "hoisted" into intelligence.py (comment at l.515); I did not check whether the old class is still called from a phase. Its only reference outside itself is `src/systems/redirection.py` (a re-export) and `core/dirty.py` domain names.
- U6. X10: `ProgressionConversionPhase` is declared in the access audit as a phase-graph writer; the comment says it is OFF (DEV-003). I did not confirm the flag at dbc85699c.
- U7. Other task writers that go through helper names I did not grep (for example a `replace(entity.task, ...)` in a system or `TaskPatch` construction beyond patches.py:942): the section E greps found none outside the files listed, but a writer that builds tasks via `setattr`/dict copies would be missed.
- U8. `ActionIntentAdapter._traces` (action_intent.py:126) is a class-level in-memory list of IntentTrace; I did not check who reads it or whether it counts as "the decision trace" for this ticket.
- U9. The three `in_place_survival_update` branches (R07a-c) are written as one line at l.331; the ticket's REST_MIN_SLEEP_DEBT 20.0 and EAT_CARRIED_MIN_HUNGER 40.0 values match what I read.

---
# v2 additions (rpg-planner rulings on v1 section G; all read from dbc85699c with `git show`/`git grep`, label **inspected**)

## H. Constants read in v2 (answers U2 and U4)

| constant / helper | value and kind | file:line | rows it touches |
|---|---|---|---|
| `STARVING_LINE` = `HUNGER_LINE` | 95.0, C | core/need_lines.py:6 | R03, R07, R08 |
| `SLEEP_LINE` | 98.0, C | core/need_lines.py:7 | R03, R07a, R08 |
| `closing_recent_ticks` | 10, D | data/content/strategy/engagement_settings.yaml:19 (read by engagement_hold.py:52, checked >= 1 at load) | R03, R05, R08, R24 |
| `engagement_hold_ticks` | 21, D (load-checked >= `ceil(100/(10x0.5))+1` = 21) | same file :18 | `is_engaged` (R13, R22) |
| `ATTACKED_RECENTLY_WINDOW_TICKS` | 10, C | tactical_threat.py:143 | R03, R08, target selection |
| `NEED_WAKE_CADENCE` | = `SystemCadence.strategic_intelligence` default (C; the yaml comment says 10) | need_wake.py:8 | R08, X03 |
| `EAT_AT_CORPSE_REACH` (= `CARCASS_NEAR`) | 2.0, C | engine/domain/core_actions.py:70 | R07c |
| `need_rates(entity)` | (hunger, sleep) per tick = base x `NEED_LEVEL_RATE_SCALE[level]` of the body's need profile (D, catalog need profile chosen by the `need_profile_id` property, else `profile_id_for(species, role)`); the base rates are C in biological_needs.py | engine/biological_needs.py:93-120 | R01 (accrual), R07a, R08 |
| `PositioningService.find_nearest_cover` | search radius `max_dist` 5 tiles, C default; nearest walkable tile with no line of sight to the threat | engine/positioning.py:15-47 | R14 |
| `PositioningService.identify_chokepoints` | radius 8, C default; a chokepoint is a tile with blocked tiles on both sides (`state.blocked_tiles`) | positioning.py:50-83 | R19 |
| `PositioningService.get_bracketing_position` | 1 tile from the target on the far side from the ally (formula, no constant); fallback (tx+1, ty) | positioning.py:86-109 | R16 |
| `PositioningService.find_intercept_position` | 2 tiles ahead of the target along its goal vector (C, `round(u*2)`); a target that itself pursues is aimed at where it is | positioning.py:112-145 | R18 |
| `PositioningService.find_guard_position` | 1 tile from the ward towards the threat (C); no threat: ward x+1 | positioning.py:148-178 | R10, R17 |
| `retreat_destination` | order: (1) `RETREAT_STEP` 10.0 away from the sorted threat positions, clamped into the containing region; (2) half that distance only when (1) exists but `propose_target` refuses it; (3) own `strategic.home_region_id` region centre; else None = hold own tile. Accepted only if the clamped point is strictly farther from the nearest threat | tactical_destinations.py:30, 61-79, 98-122 | R03, R05, R06, R13, R15 |
| `wander_destination` | seeded point in a square of half-width `WANDER_RADIUS` 5.0 (C), via `DeterministicRNG(state.seed)` Domain.TACTICAL tick/entity id; None outside every region | tactical_destinations.py:32, 82-95 | R12 |
| `FLIGHT_REASONS` | {PANIC_RETREAT, SAFETY_PRESSURE_RETREAT, LEASH_RETURN, AVOID_HOSTILE, FLEE_THREAT}, C | candidate_selector.py:53 | R24, X04 |
| mode speed multipliers | PURSUE 1.2, RETREAT 1.5, WANDER 0.5, REPOSITION 1.1, REGROUP 1.0, GUARD 1.0, HOLD 0.0, C | movement.py:376-380 | X08 |

Correction to v1 section F: R06's KEEP_DISTANCE does not "go through" the free-swing guard in effect. Every `avoid_what_can_eat_me` result is wrapped at tactical.py:329, but `KEEP_DISTANCE` is not in `FLIGHT_REASONS`, so `_flight_reason` returns None and the update comes back unchanged. Only FLEE_THREAT can be replaced there.
U3 (ruling): R05's fixed order (the safety retreat beats a pressing need whatever the need level) is an INPUT TO THE COGNITION REWORK, no change now.
Every value above is a code constant except those marked D (`closing_recent_ticks`, `engagement_hold_ticks`, the need profile level scales and safety profile levels). None of the reflex gate thresholds in section B is data.

## I. Dead and dormant paths (for TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS; answers U5, U6, U8)

| id | path | finding | evidence |
|---|---|---|---|
| D1 | `systems/strategic_systems/redirection.py` `StrategicRedirectionSystem.enforce` (re-exported by `systems/redirection.py`) | NOT wired into the pipeline. The same logic was hoisted into `StrategicIntelligenceSystem` (intelligence.py:514-566, row X06). Only tests call `enforce` (tests/unit/strategic/test_redirection.py:36, test_death_ends_live_projects.py:158, test_intelligence_routine_blockers.py:65); `tests/unit/engine/test_propose_target_single_path.py:222` asserts the name is absent from `engine/pipeline.py`; `tests/architecture/test_unwired_subject_check.py:109` lists it as unwired. `core/dirty.py:29,534` only names a dirty domain "redirection". | section K, first grep |
| D2 | `domains/progression/phase.py` `ProgressionConversionPhase.execute` and `resolver.py` task writers (BLACKSMITH_REPAIR, BLACKSMITH_CRAFT, ASK_INFORMATION) = row X10 | DORMANT. Registered at pipeline.py:395 under flag `ENABLE_PROGRESSION_EVOLUTION`; the default is `FeatureMode.OFF` (domains/optimization/feature_flags.py:58; docs/guides/feature_flags.md:51 says OFF). `run_phase` returns the update untouched and counts `skip_progression_conversion` when the mode is OFF (pipeline.py:113-115), so phase.py:35's own default (`progression_conversion_enabled` True) is never reached while the flag is OFF. I did not search run configs / scenarios for an ON override (see L). | section K, second grep |
| D3 | `ActionIntentAdapter._traces` / `get_traces()` (action_intent.py:42-50) | WRITE-ONLY in `src/`: only tests read it (tests/integration/economy/test_crafting_live_path.py:103, tests/simulation_quality/test_grade_regression.py:483, tests/unit/domains/adventure/test_craft_upgrade_execution.py:68; `clear_traces()` in several integration/unit tests). No src reader and no sink to a trace file. It is a class-level list that grows for the life of the process (cleared only by tests). | section K, third grep |

## J. Writers found by the extra sweeps (answers U7)

Greps run: `setattr(`, `__dict__`, `object.__setattr__`, `.task = `, `task.payload[`, `payload.update(`, `work_kind =` over `src`, read for task/payload/work_kind lines only.
Found:
- `engine/apply.py:793` `object.__setattr__(res, "task", changes.get("task", entity.task))`: the authoritative apply of a staged task patch (the commit step). Not a reflex; every decision above reaches state through it.
- `core/update_models/body.py:54` `new_payload.update(other.payload_set)`: the merge of two staged task updates; a later update's keys win. Order matters when two writers stage a task in one tick (a brain update and an action-phase annotation). Not a new decision.
- `engine/domain/core_actions.py:200,273,348,454,522` `replace(entity.task, payload={..., "outcome": "FAILURE", "reason": ...})`: failure annotations of an action's own task (the reason is a failure code, not a decision reason).
- `certification/scenarios.py:333,387`: fixtures that build a TaskComponent (scenario setup, not live decision code).
- Zero hits for `setattr(`, `__dict__` or `.task = ` writing a task in `src/`.
So no new decision writer beyond X01-X11 turned up. A writer that builds a `TaskComponent` through a differently named helper would not match; the `TaskComponent(` grep is on the close list (K).

## K. Search method additions (re-run at close, `R=dbc85699ceb132ec09419a4c82fc621041d3d949`)

- `git grep -n -E "StrategicRedirectionSystem|systems\.redirection|strategic_systems\.redirection" $R -- src tests tools`
- `git grep -n -E "ENABLE_PROGRESSION_EVOLUTION|progression_conversion_enabled" $R -- src data docs/guides/feature_flags.md` (at close add `-- .` to catch scenario/config overrides)
- `git grep -n -E "get_traces\(|clear_traces\(" $R -- src tools tests`
- `git grep -n -E "setattr\(|__dict__|object\.__setattr__|\.task *= |task\.payload\[|payload\.update\(|work_kind *=" $R -- src`
- to add at close: `git grep -n -E "TaskComponent\(" $R -- src` and `git grep -n -E "\"reason\": *\"[A-Z_]+\"" $R -- src/engine` (the reason strings the enum must cover)
- file reads for H: need_lines.py, engagement_settings.yaml, positioning.py, tactical_destinations.py, biological_needs.py:90-125, candidate_selector.py:53, core_actions.py:70, pipeline.py:107-135.

## L. Still not sure about after v2

- V1. `NEED_WAKE_CADENCE`'s 10 is from the yaml comment; `cadence.py` not opened.
- V2. Whether any run config or scenario turns `ENABLE_PROGRESSION_EVOLUTION` ON (searched src, data, the flag guide only).
- V3. `NEED_LEVEL_RATE_SCALE` and the base rates (`BASE_HUNGER_RATE`, `BASE_SLEEP_DEBT_RATE`) are named, not valued.
