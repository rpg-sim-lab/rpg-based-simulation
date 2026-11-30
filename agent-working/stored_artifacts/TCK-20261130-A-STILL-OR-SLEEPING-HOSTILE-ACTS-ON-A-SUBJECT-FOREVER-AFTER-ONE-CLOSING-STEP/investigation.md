---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP
artifact_type: investigation
---

Status at close (2026-11-30): this investigation was written BEFORE the build (INSPECTED on main 56b538ac6; nothing run then). The designer's rulings (f8a5b984) answered its four questions: legality.py:309 keeps 'no tick = closing not read'; coming_for(tick=None) is False; TARGETED goes False while CLOSING stays True; a restored body with last_moved_tick None reads not closing. The 24 committed manifests did not red.

# Investigation: closing is an act only while recent (caller list)

Evidence label: INSPECTED on main 56b538ac6 (grep and reading only; nothing run). Ticket: the rule is `closed_the_distance(other, subject, tick)` true only if today's test holds AND `other.navigation.last_moved_tick` is not None AND `0 <= tick - last_moved_tick <= W` (`closing_recent_ticks: 10`).

## 1. The call graph (who reads closing)

`closed_the_distance` (tactical_threat.py:109) has exactly two callers, both in tactical_threat.py: `hostile_acts_on` (:152, tick is a REQUIRED int) and `coming_for` (:159, tick is Optional, default None). Everything else reaches closing through those two.

### Direct callers

| # | Caller (file:line) | Reads | Passes a tick? | None tick today | After the change |
|---|---|---|---|---|---|
| 1 | tactical_threat.py:152 `hostile_acts_on` | closing OR hit | yes, required `tick: int` | n/a (cannot be None by type) | closing bounded by W |
| 2 | tactical_threat.py:159 `coming_for` | closing OR hit (hit only with a tick) | optional | closing reads, UNBOUNDED; hit half skipped | closing NOT read; the whole function is False with no tick |

### Through `hostile_acts_on` / `need_yields`

| # | Caller | Tick source | Notes |
|---|---|---|---|
| 3 | tactical_threat.py:168 `need_yields` | its own required `tick: int` | |
| 4 | tactical.py:93 `_panic_holds` (hostile_acts_on over threats) | required `tick: int` | panic flight past the consequence line |
| 5 | tactical.py:163 `_need_path_first` (need_yields) | `tick` param | via classify_neighbours hostiles; called from tactical.py:171 `_panic_yields_to_need` and the main order |
| 6 | ai/goals/present_threat.py:36 `acting_threat_to` | `state.tick` | callers: ai/goals/scorers.py:67 and :243; tools/rpg_measure spies only wrap it |
| 7 | any `need_pull` site | (need_pull.py:89 only documents the pair) | no call |

### Through `coming_for`

| # | Caller | Passes tick? | Notes |
|---|---|---|---|
| 8 | appraisal.py:126 `appraise` (THREATENING, THREAT_RANGE) | `tick` kw, typed `Optional[int]` | called only from hostility.relation (hostility.py:105) |
| 9 | hostility.py:54 `is_engaged` | `tick: Optional[int] = None` | the "engaged" test; also closing half is the whole of what a None tick reads |
| 10 | tactical_threat.py:87 `present_threat_terms` -> TARGETED | `tick: Optional[int] = None` | callers: tactical_threat.py:101 `present_threats`, :106 `safety_retreat_warranted`, tactical_rest.py:63, work_wake.py:16 (state.tick), tactical.py:267 (state.tick), :313 (state.tick), ai/goals/present_threat.py:31 (state.tick) |
| 11 | tactical_threat.py:90 `_is_closing` (CLOSING flight term) | no tick, reads `last_position` itself | OUT OF SCOPE by the ticket; stays sticky; a note only |

### Through `is_engaged`

| # | Caller | Tick source |
|---|---|---|
| 12 | hostility.py:85 `faction_hostile` (RelationContext.combat_engaged) | its `tick` kw (Optional) |
| 13 | candidate_selector.py:129 `_adjacent_hostile` | `when[1]`: movement path passes `clock_of(state)` = `state.tick` (candidate_selector.py:363, pipeline_phases/movement.py:276); scheduler.py:107 passes `state.tick` |
| 14 | tactical_hold.py:95 | `state.tick` |

### Through `relation` / `faction_hostile` / `appraise` (so reaches 8 and 12)

`relation` callers: tactical_avoid.py:35 `classify_neighbours` (tick param, default None; callers tactical.py:98, :171, :301 all pass a tick), tactical.py:154 (tick), hostility.py:114 `perceived_hostile`, :122 `is_feeding_kill` (state.tick), :135 `attack_allowed` (tick Optional), ai/goals/opening_steps.py:127 (state.tick), candidate_selector.py:129.
`attack_allowed` has ONE caller: legality.py:309, with `tick=getattr(state_or_context, "tick", None)`.

## 2. Callers that can pass NO tick (the ticket's required list)

Production:
1. **legality.py:309** `verify_attack_legality` -> `attack_allowed(tick=getattr(state_or_context, "tick", None))`. A caller that hands a context WITHOUT `.tick` gets None. All four combat.py call sites (:166, :268, :342, :444), tactical.py:443 and tactical_flight_guard.py:72 pass the `state`, which has a tick, so today none is None in production. Today None reads closing UNBOUNDED; after the change it reads NOTHING. Risk is confined to a future or test caller with a tick-less context. DESIGNER QUESTION 1.
2. Defaults that nobody in production uses without a tick: `is_engaged(tick=None)`, `coming_for(tick=None)`, `present_threat_terms(tick=None)`, `present_threats`, `safety_retreat_warranted`, `classify_neighbours(tick=None)`, `_has_tactical_hostiles(tick=None)`, `unengaged_adjacent_hostile(tick=None)`, `movement_target(..., when=(False, None))` default. I found no production call site that omits the tick (every one passes `state.tick` or a threaded `tick`); the defaults exist for tests and tools.

Tests that rely on a None tick (they would LOSE the closing reading, and the fixtures stamp only `last_position`, never `last_moved_tick`):
- tests/unit/engine/test_notice_unengaged_hostile.py:71-74 (`unengaged_adjacent_hostile(w, ents)` with no tick, `closing=` fixtures).
- tests/unit/engine/test_action_task_does_not_move.py:153/156, test_hold_wait_takes_no_step.py:82-124, test_engaged_adjacent_hostile_takes_no_stored_step.py:63 (`movement_target` default `when`).
- tests/mechanic_scenarios/test_decision32_notice_and_decide.py:101 (`unengaged_adjacent_hostile(e, st.entities, index)`).
- test_coming_for_reads_only_observables.py, test_acting_hostile_is_an_act_not_a_state.py, test_appraisal.py, test_safety_retreat_needs_present_threat.py, test_rest_in_place.py, test_in_danger_reads_a_hit_the_subject_felt.py, test_retreat_ends_with_its_threat.py, test_need_scorers.py, test_surv07_precedence_grid.py, test_surv07_hunt_project_grid.py, test_strategic_regroup_keeps_the_step_time.py, test_group_hit_records_every_attacker.py, test_engagement_hold.py, tests/mechanic_scenarios/test_engaged_subject_does_not_walk_a_stored_target_through_kernel.py, test_conflict04_movement_layer.py.
  Count (grep): 12 of these files set `last_position` and NONE of them set `last_moved_tick`. Every closing fixture in them reads as "not closing" after the change until the fixture stamps `last_moved_tick = tick - 1`.

## 3. What a None tick does, per function (today -> after)

| function | today | after |
|---|---|---|
| `closed_the_distance` | (no tick param) reads closing unbounded | takes `tick`; False when tick is None or last_moved_tick is None or outside 0..W |
| `coming_for(tick=None)` | closing reads | False |
| `is_engaged(tick=None)` | own target, then closing | own target only |
| `present_threat_terms(tick=None)` | TARGETED from closing | no TARGETED |
| `hostile_acts_on` | n/a | bounded |
| appraisal THREATENING (tick None) | closing reads | not read |

## 4. Facts the plan depends on (all INSPECTED)

- `last_moved_tick` exists and is stamped by every move: movement.py:589 (`current_tick if success and effective_target != position`), pipeline_phases/movement.py:500 (swap), movement.py:287 (yield displacement; stamps it but NOT `last_position`, so a displaced still body can read recent: the ticket's known limit). `navigation_component.py:50`: None = never stepped; patches.py:351; checkpoint_fields.py:120 (restored states that predate it read None, so closing is not read for them: an expected effect).
- Stamp clock: the movement phase stamps `current_tick`; the brain next reads at tick+1, so a mover's `tick - last_moved_tick` is 1. A body that stepped on the last tick reads 1, never 0. The ticket's `0 <=` bound is therefore only reached by a same-tick read (tests).
- `engagement_hold_ticks` lives in data/content/strategy/engagement_settings.yaml, schema content/schema.py:486 (`Field(ge=1, strict=True)`), loaded and checked in src/engine/engagement_hold.py (:36-46) and at `configure_behavior_consumers` (behavior_consumers.py:14,37). `closing_recent_ticks` sits beside it, same family, so it is part of the catalog fingerprint.
- The own-job kit's FC-1 counter (evidence/3b-perceived-decisions-kit, af253219b, `perceived_decisions_logic.py:365-402`) already defines "still" as `last_moved_tick` None or more than 10 ticks ago: the same bound as W=10.

## 5. Questions for the designer (before code)

1. Tickless context at legality.py:309: keep "no tick = closing not read" (the ticket's rule), or make `verify_attack_legality` require a tick? Today no production path omits it.
2. `coming_for(tick=None)` now returns False outright. Is that wanted for the 12+ tests that call it tickless, i.e. do they get a tick stamped or a `last_moved_tick` stamped in their fixtures (the plan assumes both)?
3. `present_threat_terms` TARGETED and the `_is_closing` CLOSING term can now disagree for a still body (TARGETED False, CLOSING True). The ticket says leave CLOSING; confirm the flight still fires from CLOSING alone for a still closer (AGENCY-07).
4. Does a restored checkpoint with `last_moved_tick` None (checkpoint_fields.py:120) reading "not closing" need a note in the divergence?
