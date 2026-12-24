---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT
artifact_type: plan
tags: []
---

# Plan: the town answers an attack inside it (step A: DangerReport + defend scoring)

Plan only. APPROVED_WITH_NOTES by rpg-planner (2026-12-22); its notes A-D and rpg-designer's final answers are folded in below. No src until #1203 has merged. Base 588b845a1. Design basis: `design_read.md` v2; owner answers #1093 7753579941; P2 dispatch #1093 7935280116; rpg-planner rulings on Q1, Q2 and items a-e (2026-12-22). Final text: it replaces the earlier sections 1-8. Every code statement is from reading source; nothing was run. Line numbers must be re-read after #1203 merges.

## 1. The record: DangerReport

- **Type:** frozen typed dataclass in `src/core/cognition.py` beside `KnownPlace`: `kind` (enum `DangerKind`, only `ATTACK` for now), `source_id` (Optional), `affected_id`, `place`, `first_tick`, `last_tick`, `sense` (SEEN | HEARD). Neutral shape (rpg-planner ruling on Q2): a later kind of danger is a new enum value, not a new record.
- **Home:** `MemoryModel.dangers`, declared LAST (after `navigation`, `cognition.py:~475`), bounded; `to_canonical_dict` shows it only when non-empty; append-only row in `src/engine/checkpoint_fields.py`.
- **Key and merge:** `(kind, affected_id, source_id)`. A report with no source merges with one of the same kind and affected_id whose place is within `report_merge_radius_tiles`. When the source is later seen, that report is upgraded in place (source_id set, sense SEEN), never duplicated. A merge refreshes `last_tick` and `place`.
- **Writer:** one phase, `DangerReportPhase` (`src/engine/danger_reports.py`), modelled on `KnownPlacesPhase` (`known_places.py:781`), writing through `cognition_bundle_set`. **Clock:** the sim tick.
- **Ends, each named:** `source_dead_seen` (only with a source_id; the holder perceives it dead), `place_reached_empty` (holder reaches the place and perceives no hostile source), `forgotten` (`tick - last_tick` > `danger_report_forget_ticks`), `evicted` (over `danger_reports_max`, oldest `last_tick` first).
- **Who gets a report:** never the affected body itself, nor the source of that hit.
- **Consumers:** defend scorer (this ticket); later readers of "danger happened at P" (place avoidance) can use `kind`, `place`, `last_tick` unchanged. One reader module with a pinning test like `test_perceived_places_have_one_reader.py`.

## 2. Hearing: the PerceptionGate, read-only

- One function, `hearer_admits(hearer, distance) -> bool` in `danger_reports.py`, is the only admission rule: hearer not asleep (`is_asleep`) and not lodged, distance <= `alarm_hear_radius_tiles` (outer bound), and `PerceptionGate.can_perceive(hearer, {"noise": cry_noise_level}, {"distance": d})` (`src/world/perception/gate.py:185`) with no other signal and no `reach`, so only hearing can admit. Nothing is added to `emitted_signals`; no other observer's perception changes. No filter by allegiance or kind: a hostile may hear it; scoring decides.
- A body cries when it took a damaging hit this tick and its body model has `cries_out` (data, default true).
- **Reach (rpg-planner's arithmetic from gate.py and perception_settings.yaml, not executed):** at `very_high`, hearing low reaches 8 tiles, medium 16, medium_high 18, high 19; nobody hears at 20. rpg-designer: about 16 for townsfolk is fine (final). 20 stays the outer bound and the distance where closeness reaches `defend_far_factor`. Any change stays inside `hearer_admits`.
- **Known limit:** no occlusion (the gate's src callers pass no `terrain_modifier`); a cry carries through walls. Goes into ch04.
- SEEN: a body within the witness radius that perceives the hit through the existing sense gate records source and affected.

## 3. Defend scoring

- `CombatEngageScorer` (`scorers.py:210`) builds one candidate list: today's seen hostiles (full base, unchanged) and `reported_dangers(entity, state)`. It returns the single highest GoalScore; ties go to the seen target.
- Heard/reported score = today's base x `defend_weight` x closeness x relation x can-win. **Invariant:** every factor is in [0,1], load-checked, so reported <= seen. Tested.
- `defend_weight`: per archetype in `entity_archetypes.yaml`, read as a number, never by name.
- **relation factor** (rpg-designer, final), read from state and the relationship catalog, holder -> affected: `same_faction` 1.0; `trusted` 0.8 when the catalog row has hostility "none" and trust "high"; `other` 0.3; `hostile` 0.0 when the holder is hostile to the affected body (so nobody walks over to "defend" its own target; design read 2.1 "whose victim it is not hostile to"). Merchants are answered at 0.3 (disclosed).
- **can-win:** no known source -> 1.0 (unknown is no reason to hold back; the normal appraisal runs on sight). Source known and perceived now -> through the #1203 seam (`src/engine/power_judgement.py`). Source known but not perceived now -> the holder's believed power through the seam, never the live body. Step B (side strength) is a later change inside that seam, measured apart.
- Target order: after self-defence, "attacking an ally I hold a report on" (`candidate_selector.py`).
- Flee is not in step A (rpg-designer). Known limit for the PR body: healthy workers who only hear a cry do not scatter.

## 4. The heard objective: how it is walked, replaced and ended

- **GoalScore:** kind COMBAT_ENGAGE, `target_id` = `report_target_id(report)`, one helper built only from fields that never change (kind, affected_id, first_tick), so an in-place upgrade does not orphan the objective; matching compares the helper's output over the holder's reports and never parses the string, `target_pos` = report place, `target_entity_id` None, `metadata={"obj_kind": ObjectiveKind.REACH_LOCATION}`. The generic branch of the strategic pass makes the ObjectiveState from exactly these fields (`intelligence.py:~1480-1500`).
- **Walk:** `_resolve_target_position` (`tactical.py:826-887`) finds no typed entity, `int()` raises ValueError, `literal_eval` raises SyntaxError (both caught), and falls back to `obj.target_position` (`:885`). `_reach_location_step` (`tactical_objective.py:69-77`) walks to it. `_held_target_unperceived` (`:127-134`) returns False because `target_entity_id` is None. The step runs from `tactical.py:347-348` when no hostile is in sight.
- **Place moves:** a refreshed report moves `place` under a constant `target_id`; `_target_position_moves` / `retarget_search_objective` (`live_record_route.py`) gains the report-target case.
- **Seen takes over:** the seen candidate has the same goal kind and a different target, so `route_live_record` returns no update and the candidate would face the lock and retention margin (`project_switch_rules.py:42-77`). With equal factors it may not clear them. So add one re-point beside the three existing ones, `repoint_report_to_seen` (`live_record_route.py`): current COMBAT_ENGAGE project whose active objective is a report target, candidate naming a perceived hostile body -> same project, report objective RESOLVED, new DEFEAT_ENEMY objective with `target_entity_id`, the project takes the candidate's score (else it keeps the lower heard score and loses later switches too easily), no switch check. Pattern: `repoint_to_consume` (`work_shift.py:89-95`).
- **End:** `_reach_location_step` returns a no-op once arrived, and `objective_outcome` (`entity_target_objective.py:128-137`) has no rule for this objective, so it would hold forever. Add `report_outcome` there: no report of the holder matches the objective's target id -> one terminal result, FAILED / ABANDONED (as `contract_objective_outcome` does). The named end cause is recorded by the phase, not inferred here.
- **Preemption:** `threat_resolved` leaving a healthy holder unlocked is normal weighing (the candidate still has to beat score plus retention margin); no bypass is added. The scenario test keeps the arrival check and the kit counts preempted responses.

### Wake: what makes a working or resting guard re-decide (read, not executed)

- The strategic pass serves only `StrategicWorkQueue.build` candidates (`work_queue.py:32-160`) and scores intents on the strategic cadence, 10 ticks (`cadence.py:25`; gate in `fused_strategic_pass`, `intelligence.py:~276`).
- A held task runs no brain. `Scheduler._is_need_woken` (`scheduler.py:~75-105`) wakes a WORK holder only on a present threat (`work_wake.py:12`), a sleeper only on an interruption, an INTERACT holder only on hunger. **So a new report wakes nobody today.**
- Trigger: one predicate, `has_new_report(entity, tick)` (a report with `first_tick == tick - 1`), used in two places: `_is_danger_woken` added to the woken list in `_critical_item` (`scheduler.py:160-161`), and a tier-3 entry in `StrategicWorkQueue.build` that also forces intent evaluation that tick. Stateless, like the other wakes.
- **Shift holders (rpg-planner):** a WORK holder is woken by a new report only if its best reported candidate would win the ordinary project switch (same score, retention margin and lock rule as `ordinary_switch_allows`, `project_switch_rules.py:42`), read-only, through one shared function used by the wake and the switch. A guard who will answer wakes and forfeits the wage; anyone else keeps working and is paid. Bodies not on a shift wake as above. Sleepers get no report (excluded by `hearer_admits`).
- Test: a guard on another project (and one on a held shift) receives a report and re-decides; the 100-tick answer target is then not failed for lack of a wake.

## 5. Settings (data, no literals in src)

New `data/content/perception/danger_settings.yaml` with a loader and load checks: `alarm_hear_radius_tiles` 20, `cry_noise_level` very_high, `danger_reports_max` 4, `danger_report_forget_ticks` 300, `report_merge_radius_tiles` (planner default, not measured), `defend_far_factor` 0.5, `relation_factor` {same_faction 1.0, trusted 0.8, other 0.3, hostile 0.0}. `defend_weight` on archetypes, `cries_out` on the body model. Step B settings are decided after #1203.

## 6. Seams and files

Outside calls into `src/engine/danger_reports.py`: `DangerReportPhase.apply` (pipeline), `reported_dangers(entity, state)` (scorer and target order), `report_target_id(report)`, `has_new_report(entity, tick)` (scheduler and work queue), `report_would_win(entity, state)` (the shift-holder wake), `report_outcome(entity, project, objective)` (strategic pass), `hearer_admits(hearer, distance)` (phase only, kept as one function). The real-combat-pairs reader moves from `phase.py:226` to a shared function used by both phases.

New: `danger_reports.py`, `danger_settings.yaml`, `src/content/danger_settings.py`, tests. Edit: `core/cognition.py`, `engine/checkpoint_fields.py`, `ai/goals/scorers.py`, `ai/goals/live_record_route.py`, `engine/candidate_selector.py`, `domains/combat_engagement/phase.py` (moved reader), `systems/strategic_systems/entity_target_objective.py`, `systems/strategic_systems/work_queue.py`, `systems/strategic_systems/intelligence.py` (forced evaluation), `engine/scheduler.py`, pipeline registration, archetype and body-model data, ch04, ch07, parity rows (with priority and test path), `intentional_divergences.md`, `registries/mechanisms.yaml` (rpg-planner owns content; ask). Not `core/state.py`, not `updates.py`.

## 7. Order, collisions, open items

- #1203 first (phase, selector, appraisal, candidate_selector, engagement_candidates, hostility, tactical_objective, power seam), then rebase and re-read line numbers. #1206 (ubuntu 8b): one `checkpoint_fields.py` row and 5 lines of `scorers.py`, small text merges only.
- Steps: A (this), B (side strength), C (group contract) only if measured as needed.
- PR body must say: the accepted "hear radius 20" is about 16 in practice for townsfolk; merchants are answered at 0.3; healthy workers who only hear a cry do not scatter.
- Executed hits-to-kill table: asked for a host slot with a kit, after q238/q239.

## Deviations (implementation, 2026-12-22)

1. **Wake.** The plan wakes the brain on a new report and asks a `report_would_win` function. A brain woken then runs with the old project (the switch happens later in that tick) and a shift holder would never be woken again. So the strategic pass alone weighs a new report (`has_new_report`), and the scheduler wakes a working body (`report_wants_brain`) only once the report is its current project. `report_would_win` is not needed: the switch is the rule. Lines at 6984ae31a: `danger_reports.py:297` (`has_new_report`), `:314` (`report_wants_brain`); `intelligence.py:279`; `work_queue.py:70`; `scheduler.py:162`.
2. **Work queue** tier 1, not tier 3.
3. **Target order** is in `tactical.py` (`target_score`), not `candidate_selector.py`.
4. **Held task** is dropped by `release_held_task` in `pursue_objective` (the walk step writes no task).
5. **Values the plan does not give:** `report_merge_radius_tiles` 3, `cannot_win_factor` 0.5.
6. **Faction verdict:** one new call site, `_relation`. The owner approved its one row in the pinned list (#1093 7949758094, 2026-12-22); the PR body discloses it.
7. **judge_power** (after #1203) reads true power for a FOUGHT opponent even when unseen; it is called as it is. Lines at 6984ae31a: `power_judgement.py:61` (true power read), `:91-99` (`_basis` returns FOUGHT without `seen`); caller `danger_reports.py:242-247` (`_can_win`).
8. **Who gets an answer** (owner #1093 7950561442): 0.3 only through a row with hostility none and some trust; no answer against a known attacker the hearer is not hostile to (`_relation`, placed at the report's place); `report_outcome` ends a walk that would no longer be answered.
