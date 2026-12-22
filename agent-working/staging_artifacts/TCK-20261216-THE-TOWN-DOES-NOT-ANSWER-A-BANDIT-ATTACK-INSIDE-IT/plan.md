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

Plan only. No src until rpg-planner approves this text AND #1203 has merged. Base 588b845a1. Design basis: `design_read.md` v2; owner answers #1093 7753579941; P2 dispatch #1093 7935280116; rpg-planner rulings on Q1, Q2 and items a-e (2026-12-22). Final text: it replaces the earlier sections 1-8. Every code statement is from reading source; nothing was run. Line numbers must be re-read after #1203 merges.

## 1. The record: DangerReport

- **Type:** frozen typed dataclass in `src/core/cognition.py` beside `KnownPlace`: `kind` (enum `DangerKind`, only `ATTACK` for now), `source_id` (Optional), `affected_id`, `place`, `first_tick`, `last_tick`, `sense` (SEEN | HEARD). Neutral shape (rpg-planner ruling on Q2): a later kind of danger is a new enum value, not a new record.
- **Home:** `MemoryModel.dangers`, declared LAST (after `navigation`, `cognition.py:~475`), bounded; `to_canonical_dict` shows it only when non-empty; append-only row in `src/engine/checkpoint_fields.py`.
- **Key and merge:** `(kind, affected_id, source_id)`. A report with no source merges with one of the same kind and affected_id whose place is within `report_merge_radius_tiles`. When the source is later seen, that report is upgraded in place (source_id set, sense SEEN), never duplicated. A merge refreshes `last_tick` and `place`.
- **Writer:** one phase, `DangerReportPhase` (`src/engine/danger_reports.py`), modelled on `KnownPlacesPhase` (`known_places.py:781`), writing through `cognition_bundle_set`. **Clock:** the sim tick.
- **Ends, each named:** `source_dead_seen` (only with a source_id; the holder perceives it dead), `place_reached_empty` (holder reaches the place and perceives no hostile source), `forgotten` (`tick - last_tick` > `danger_report_forget_ticks`), `evicted` (over `danger_reports_max`, oldest `last_tick` first).
- **Consumers:** defend scorer (this ticket); flee for low-defend bodies (reads `sense == HEARD` and `place`, section 2); later readers of "danger happened at P" (place avoidance) can use `kind`, `place`, `last_tick` unchanged. One reader module with a pinning test like `test_perceived_places_have_one_reader.py`.

## 2. Hearing: the PerceptionGate, read-only

- One function, `hearer_admits(hearer, distance) -> bool` in `danger_reports.py`, is the only admission rule: hearer not asleep (`is_asleep`) and not lodged, distance <= `alarm_hear_radius_tiles` (outer bound), and `PerceptionGate.can_perceive(hearer, {"noise": cry_noise_level}, {"distance": d})` (`src/world/perception/gate.py:185`) with no other signal and no `reach`, so only hearing can admit. Nothing is added to `emitted_signals`; no other observer's perception changes. No filter by allegiance or kind: a hostile may hear it; scoring decides.
- A body cries when it took a damaging hit this tick and its body model has `cries_out` (data, default true).
- **Reach (rpg-planner's arithmetic from gate.py and perception_settings.yaml, not executed):** at `very_high`, hearing low reaches 8 tiles, medium 16, medium_high 18, high 19; nobody hears at 20. The lead is confirming the shorter reach with the owner; either answer changes only `hearer_admits`.
- **Known limit:** no occlusion (the gate's src callers pass no `terrain_modifier`); a cry carries through walls. Goes into ch04.
- SEEN: a body within the witness radius that perceives the hit through the existing sense gate records source and affected.

## 3. Defend scoring

- `CombatEngageScorer` (`scorers.py:210`) builds one candidate list: today's seen hostiles (full base, unchanged) and `reported_dangers(entity, state)`. It returns the single highest GoalScore; ties go to the seen target.
- Heard/reported score = today's base x `defend_weight` x closeness x relation x can-win. **Invariant:** every factor is in [0,1], load-checked, so reported <= seen. Tested.
- `defend_weight`: per archetype in `entity_archetypes.yaml`, read as a number, never by name. `relation` classes read from state: `same_faction`, `allied` (existing relation catalog), `other`. Open: rpg-designer confirms `allied` in place of `ally_trust_high`.
- can-win: through the #1203 seam (`src/engine/power_judgement.py`). Step B (side strength) is a later change inside that seam, measured apart.
- Target order: after self-defence, "attacking an ally I hold a report on" (`candidate_selector.py`).
- Flee: a HEARD report with low defend_weight raises the existing flee proposal by `heard_report_flee_lift`. Open: the value is not in the owner-accepted table; rpg-designer is asked.

## 4. The heard objective: how it is walked, replaced and ended

- **GoalScore:** kind COMBAT_ENGAGE, `target_id` = `"report:<affected_id>:<source_id or none>"`, `target_pos` = report place, `target_entity_id` None, `metadata={"obj_kind": ObjectiveKind.REACH_LOCATION}`. The generic branch of the strategic pass makes the ObjectiveState from exactly these fields (`intelligence.py:~1480-1500`).
- **Walk:** `_resolve_target_position` (`tactical.py:826-887`) finds no typed entity, `int()` raises ValueError, `literal_eval` raises SyntaxError (both caught), and falls back to `obj.target_position` (`:885`). `_reach_location_step` (`tactical_objective.py:69-77`) walks to it. `_held_target_unperceived` (`:127-134`) returns False because `target_entity_id` is None. The step runs from `tactical.py:347-348` when no hostile is in sight.
- **Place moves:** a refreshed report moves `place` under a constant `target_id`; `_target_position_moves` / `retarget_search_objective` (`live_record_route.py`) gains the report-target case.
- **Seen takes over:** the seen candidate has the same goal kind and a different target, so `route_live_record` returns no update and the candidate would face the lock and retention margin (`project_switch_rules.py:42-77`). With equal factors it may not clear them. So add one re-point beside the three existing ones, `repoint_report_to_seen` (`live_record_route.py`): current COMBAT_ENGAGE project whose active objective is a report target, candidate naming a perceived hostile body -> same project, report objective RESOLVED, new DEFEAT_ENEMY objective with `target_entity_id`, no switch check. Pattern: `repoint_to_consume` (`work_shift.py:89-95`).
- **End:** `_reach_location_step` returns a no-op once arrived, and `objective_outcome` (`entity_target_objective.py:128-137`) has no rule for this objective, so it would hold forever. Add `report_outcome` there: the report gone from the holder's memory -> objective and project closed (RESOLVED on `source_dead_seen`, ABANDONED otherwise).
- **To verify in code before src:** `threat_resolved` treats a healthy holder with nothing within 10 as unlocked, so another goal can preempt a heard objective; the scenario test must show the guard still arrives.

## 5. Settings (data, no literals in src)

New `data/content/perception/danger_settings.yaml` with a loader and load checks: `alarm_hear_radius_tiles` 20, `cry_noise_level` very_high, `danger_reports_max` 4, `danger_report_forget_ticks` 300, `report_merge_radius_tiles` (planner default, not measured), `defend_far_factor` 0.5, `relation_factor` {same_faction 1.0, allied 0.8, other 0.3}, `heard_report_flee_lift` (open). `defend_weight` on archetypes, `cries_out` on the body model. Step B settings are decided after #1203.

## 6. Seams and files

Outside calls into `src/engine/danger_reports.py`: `DangerReportPhase.apply` (pipeline), `reported_dangers(entity, state)` (scorer and target order), `report_outcome(entity, project, objective)` (strategic pass), `hearer_admits(hearer, distance)` (phase only, kept as one function). The real-combat-pairs reader moves from `phase.py:226` to a shared function used by both phases.

New: `danger_reports.py`, `danger_settings.yaml`, `src/content/danger_settings.py`, tests. Edit: `core/cognition.py`, `engine/checkpoint_fields.py`, `ai/goals/scorers.py`, `ai/goals/live_record_route.py`, `engine/candidate_selector.py`, `domains/combat_engagement/phase.py` (moved reader), `systems/strategic_systems/entity_target_objective.py`, pipeline registration, archetype and body-model data, ch04, ch07, parity rows (with priority and test path), `intentional_divergences.md`, `registries/mechanisms.yaml` (rpg-planner owns content; ask). Not `core/state.py`, not `updates.py`.

## 7. Order, collisions, open items

- #1203 first (phase, selector, appraisal, candidate_selector, engagement_candidates, hostility, tactical_objective, power seam), then rebase and re-read line numbers. #1206 (ubuntu 8b): one `checkpoint_fields.py` row and 5 lines of `scorers.py`, small text merges only.
- Steps: A (this), B (side strength), C (group contract) only if measured as needed.
- Open: owner confirmation of cry reach (lead); `heard_report_flee_lift` value and `allied` (rpg-designer).
- Executed hits-to-kill table: asked for a host slot with a kit, after q238/q239.
