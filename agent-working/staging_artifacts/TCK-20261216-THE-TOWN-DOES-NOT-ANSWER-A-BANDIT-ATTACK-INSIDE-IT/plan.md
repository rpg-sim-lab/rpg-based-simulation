---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT
artifact_type: plan
tags: []
---

# Plan: the town answers an attack inside it (step A: ThreatReport + defend scoring)

Plan only. No src until rpg-planner approves and #1203 has merged. Base 588b845a1. Design basis: `design_read.md` v2; owner answers #1093 7753579941 (fights back as a group; step B for every kind, measured apart; settings accepted); P2 dispatch #1093 7935280116.

## 1. The record: ThreatReport (durable state rule)

- **What:** frozen typed dataclass in `src/core/cognition.py` beside `KnownPlace`: `attacker_id`, `victim_id`, `place` (tile), `tick`, `source` (SEEN | HEARD). Held in a new `SpatialMemory`-sibling field `MemoryModel.threats: Tuple[ThreatReport, ...]` (bounded, `to_canonical_dict` shows the count so the form of a body with none is unchanged, as `navigation` does).
- **Owner (writer):** one phase, `ThreatReportPhase` in `src/engine/threat_reports.py`, modelled on `KnownPlacesPhase` (`known_places.py:781`). It is the only writer; it writes through `cognition_bundle_set` (no new update type, so no `updates.py` change). Inputs: this tick's real combat pairs (`_real_combat_this_tick`, `phase.py:226`, moved to a shared reader) and the body list.
- **Clock:** the sim tick. No wall time. Report age = `state.tick - tick`.
- **Lifecycle:** created on SEEN (a body within the sight radius perceives the hit by the existing gate) or HEARD (victim cried, hearer within `alarm_hear_radius_tiles`; sound goes through the signal gate, not a distance test alone). Ends by exactly one named cause, recorded in the removal: `attacker_dead_seen`, `place_reached_empty`, `forgotten` (age > `threat_report_forget_ticks`). At most `threat_reports_max` per body, oldest dropped (cause `evicted`, also named). No relaying in step A.
- **Consumers beyond this use (the coupling question):** (1) the defend scorer (this ticket); (2) flee: a HEARD report raises flee for low-defend bodies via the existing proposal; (3) known-places style readers: a report is "something dangerous happened at P", which the search-cell and travel-route avoidance can read later (not in this ticket, named so the record is not single-use); (4) the cause record observer (`cause_record.py`) can log report ends. One reader module, `src/engine/threat_reports.py`, with an architecture test pinning the reading side like `test_perceived_places_have_one_reader.py`.

## 2. Scoring (defend) and the can-win term

- `CombatEngageScorer` (`scorers.py:210`) keeps today's nearest-seen-hostile path unchanged; a second candidate set is the attackers of the body's reports (target position = report place for HEARD, the attacker's own position when perceived). Score = today's base x `defend_weight` x closeness x relation-to-victim x can-win. All four factors are properties read from data or state; no kind, role or case key.
- `defend_weight`: a number on the archetype in `entity_archetypes.yaml` (data property; owner accepted: #1093 7753579941 item 3). Not read by name anywhere in code.
- **can-win term:** calls the #1203 power-judgement seam (`src/engine/power_judgement.py`), not `appraisal.can_overcome` directly. Step B (side strength, allies weighted 1/0.5/0.25) is a separate later change inside that seam, measured apart.
- Target order (ch02 section 7, section 2.149): one new key after self-defence, "attacking an ally I hold a report on" (`candidate_selector.py`). This is what makes answerers pick the same attacker.
- Flee: no new rule; HEARD report with low defend_weight lifts the existing flee proposal.

## 3. Cry (sound)

- `cries_out` boolean on the body model (data, default true; `data/content/entities/body_models` file that carries `signals`). A damaged body with `cries_out` emits a noise signal for that tick at a level from settings; hearers are those whose hearing gate admits it within `alarm_hear_radius_tiles` (20). Routed through `emitted_signals` (`perception_signals.py:30`), not a parallel distance test.

## 4. Settings (data file, no literals in code)

New `data/content/perception/threat_settings.yaml` (loaded like `perception_settings.py`, with load-time checks, e.g. hear radius >= sight radius): `alarm_hear_radius_tiles` 20, `threat_reports_max` 4, `threat_report_forget_ticks` 300, `defend_far_factor` 0.5, `relation_factor` {same_faction 1.0, ally_trust_high 0.8, neutral 0.3}. Step B adds `side_radius_tiles` 5 and `ally_power_weights` [1, 0.5, 0.25] (in `power_settings.yaml` territory, so decided after #1203). `defend_weight` per archetype in `entity_archetypes.yaml`; `cries_out` on the body model. Values are the owner-accepted table of design_read section 4.

## 5. Expected files

New: `src/engine/threat_reports.py`, `data/content/perception/threat_settings.yaml`, `src/content/threat_settings.py`, tests (see test_plan.md). Edit: `src/core/cognition.py` (type + MemoryModel field), `src/ai/goals/scorers.py` (CombatEngageScorer), `src/engine/candidate_selector.py` (target key), `src/domains/combat_engagement/phase.py` (call-in, or none if the phase is separate), `src/engine/perception_signals.py` (cry), `src/engine/pipeline` phase registration, `data/content/entities/entity_archetypes.yaml` + body model data, `docs/mechanics/04_strategic_cognition.md`, `07_social_political_dynamics.md`, parity rows, `docs/guidelines/intentional_divergences.md`, `registries/mechanisms.yaml` (rpg-planner owns content; ask). Does not touch `core/state.py` or `updates.py`.

## 6. Collisions and order of work

- Wait for **#1203**: it edits `phase.py`, `selector.py`, `appraisal.py`, `candidate_selector.py`, `engagement_candidates.py`, `hostility.py` and adds the power seam. After it merges, rebase, re-read the hop lines in investigation.md, then code.
- ubuntu 8b: avoided by using `core/cognition.py` and `cognition_bundle_set` (no `core/state.py`, no `updates.py`). Ask rpg-planner whether 8b changes `core/cognition.py` or `MemoryModel`.
- Steps stay separate: A (report + defend), then B (side strength), then C (defence group contract) only if measured as needed.

## 7. Open questions for rpg-planner

1. Is the hearing check through the signal gate acceptable, or should a cry be a distance test (cheaper, less kind-neutral)? Plan assumes the gate.
2. The paper hits-to-kill table needs level and gear; base-only numbers are in investigation.md section 2. An executed table needs a host slot (src import).
3. Mechanism entry for the new phase: rpg-planner owns `mechanisms.yaml`.

## 8. Revision 2 (after design-fit v1 NEEDS_CHANGES, architecture-reviewer, 2026-12-22)

Verdict v1: NEEDS_CHANGES, six items. Each is answered here; sections 1-4 above are amended by these lines where they differ.

1. **Key, dedupe, optional attacker.** `ThreatReport` key = `(victim_id, tick_first_seen)` merged by `(victim_id, attacker_id or place)`: a second hit by the same attacker on the same victim refreshes `last_tick` on the one report and does not add one. `attacker_id` is Optional (None for a HEARD report with no sight). End causes for a HEARD report with no attacker: `place_reached_empty` (body reaches the place and perceives nobody hostile) and `forgotten`; `attacker_dead_seen` applies only when an attacker id is held. Reader of "perceives the attacker dead": `ThreatReportPhase` itself, from `perceived_neighbours` of the holder each tick (the same sense gate as `entity_target_outcome`, `entity_target_objective.py:55-58`).
2. **Narrowing.** The record is named "a danger event at a place": `source_id` (optional) and `affected_id` (optional) replace attacker/victim. Step A writes only attack events; fire, calamity and poison are not written by this ticket and are not forbidden by the type. Question for rpg-planner/owner: accept this neutral shape (recommended)?
3. **Checkpoint.** The new `MemoryModel` field is declared LAST (after `navigation`, `cognition.py:~475`); append-only row in `src/engine/checkpoint_fields.py` added to Expected files.
4. **Scorer merge and target.** The scorer collects both sets into one candidate list and returns the single best GoalScore by utility (max); ties go to the seen target. For a HEARD-only report, `target_pos` = report place and the objective is REACH_LOCATION toward the place (not DEFEAT_ENEMY on an unseen entity); on arrival or sight it becomes the normal seen-hostile path. This avoids the 10-tile `entity_target_outcome` abandon (`entity_target_objective.py:55`) firing at once on a 20-tile target.
5. **One distance, no side effect.** The cry is NOT added to `emitted_signals` (no change to what other observers perceive). Option (ii): `alarm_hear_radius_tiles` is the only range; the report phase admits a hearer by distance <= radius, not asleep (`is_asleep`) and not lodged, and the body model has a hearing sense. Rationale: a raised noise signal would change tracking and hiding for hostile observers, which this ticket must not do. Cost: a cry is not occluded by walls; flagged as a known limit in ch04. Load check: radius >= sight radius, tested. Question for rpg-planner: ok to skip the gate for a cry?
6. **No literals.** No numeric constants land in `scorers.py`, `candidate_selector.py` or `threat_reports.py`; every value is in `threat_settings.yaml`. The cry has no level or duration now (item 5), so none is added. `relation_factor` keys are relation classes read from state: `same_faction` (faction equal), `allied` (existing relation catalog says ally), `other`; "ally_trust_high" is replaced by the allied relation, no trust threshold.
7. **Seams list for the one reader** (`src/engine/threat_reports.py`): `reports_of(entity) -> Tuple[ThreatReport, ...]`; `answer_candidates(entity, state) -> List[Candidate]` (the scorer's only call); `report_ended(entity, report, state) -> Optional[EndCause]` (the phase). Writer is the phase only.
Rereview of revision 2 is requested; the reviewer's v1 verdict stands until then.
