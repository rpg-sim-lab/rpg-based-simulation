---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
artifact_type: investigation
tags: []
---

# Investigation: decision reads of another body at main ac759e0ba

**Regenerated 2026-11-27 from a fresh static read of `src/`; the 2026-11-25 list (25 body-read rows plus places P1-P9) was never filed.** Only its shape reached rpg-planner, so this is not a re-check. Evidence label: INSPECTED (source read, nothing executed). No run, no pytest.

## What exists at ac759e0ba (02a is on main: #955, #968)
- The gate: `src/world/perception/gate.py` (`PerceptionGate.can_perceive`). `appraisal.perceives(entity, other, night, tick)` is the one eligibility rule (alive, neither lodged, then the gate; a gate error is NOT perception, logged at ERROR). `appraise`/`relation` use it, so everything that goes through `relation()` is already gated.
- There is NO `perceived_neighbours` yet. Every neighbour read is `SimulationDomainLogic.get_neighbor_view` (radius, lodged -> empty) or `SpatialQueryService.nearby_entities`, then `SensoryFilter.filter_saliency` (top 5), then a catalog-hostility test (`are_entities_hostile`) that does NOT apply the sense gate. So the saliency top-k competes before the gate, and the gate is applied only on the `relation()` path.
- Task reads of another body: `appraisal._coming_for`, `tactical_threat` TARGETED term and `_task_acts_on`, `hostility.is_engaged`, `legality` relation context, group leader/ally reads.

## Method
Entity-table reads by file (265 hits in the decision-adjacent dirs, raw list in scratch `perc02b_raw_hits.txt`), narrowed by neighbour-query callers (`get_neighbor_view`, `nearby_entities`) and by reads of `<other>.task`. Each site read in context. D = decision read of another body (moves to `perceived_neighbours`, or a typed observable); A = allowlisted (execution / legality / accounting / group-internal, with its reason); K = known-limit for rpg-planner to rule.

## D rows: decision reads (29)
| # | site (file:line) | reads | verdict today | perceived equivalent |
|---|---|---|---|---|
| D1 | ai/goals/scorers.py:178 `CombatEngageScorer` | neighbour view r=ENTITY_TARGET_PERCEPTION_RADIUS, saliency, catalog hostility, nearest | not gated | `perceived_neighbours(r=10)` then hostility |
| D2 | ai/goals/scorers.py:223 `CombatRetreatScorer` | neighbour view r=10 to `evaluate_emotional_state` | not gated at the view | same |
| D3 | ai/goals/scorers_support.py:18 `perceived_hostiles` | view r=10 + saliency + hostility (feeds present_threat, acting_threat_to, need_yields wrappers, run ledger) | not gated | same; this is the shared helper, one edit moves 4 callers |
| D4 | engine/tactical.py:254 `evaluate_entity_intent` default | view r=10 + saliency | gated only via relation() | same |
| D5 | engine/domain/cognition.py:58 | view r=10 + saliency, feeds appraisal and D4 | not gated | same |
| D6 | engine/work_wake.py:15 `held_work_is_threatened` | view r=10 + saliency, `perceived_threats` | not gated | same |
| D7 | engine/tactical_threat.py:117-126 `_task_acts_on` (need_yields, old rows 7/8) | hostile.task target, work_kind, payload action/reason, movement_mode | reads intent | typed observables: hit record, pursuit mode + closing |
| D8 | engine/tactical_threat.py:89 TARGETED term | hostile.task.payload target_id | reads intent | closing / hit / adjacent only |
| D9 | engine/appraisal.py:118 `_coming_for` (P4) | other.task.payload target_id | reads intent | closed the distance on its last step, or hit me within the hit window |
| D10 | engine/hostility.py:45 `is_engaged` | other.task target_id (combat_engaged flag of RelationContext) | reads intent | typed hit record both ways / own task only (K1) |
| D11 | engine/legality.py:57 relation context | other.task target_id | reads intent | same as D10 |
| D12 | engine/tactical_threat.py:65 `perceived_threats` | neighbours + hostility, name says perceived | not gated | consumes `perceived_neighbours` |
| D13 | systems/strategic_systems/intelligence.py:154 `_threat_resolved` (via project_switch_rules.py:63) | `nearby_entities` r=10, true state, hostility | not gated (touches K2/K3 switch code) | `perceived_neighbours` |
| D14 | intelligence.py:337 lead confirmation | view r=10, hostility | not gated | same |
| D15 | intelligence.py:482 | view r=3 to `evaluate_salience` | not gated | same (r=3 kept) |
| D16 | intelligence.py:655 | view r=3 to `evaluate_salience` | not gated | same |
| D17 | systems/world_systems/intake.py:23-44 `evaluate_salience` | danger / dead-ally concerns from neighbours | consumes D15/D16 | corpses question: K2 |
| D18 | intelligence.py:235 | whole-world scan: any dead or differing faction (gates D15) | true state | a perceived-or-remembered test; K3 |
| D19 | ai/goals/opening_steps.py:126 `_hunt_step` | `nearby_entities` HUNT_RADIUS, then `relation()` | gated, no top-k | `perceived_neighbours(r=HUNT_RADIUS)` |
| D20 | engine/tactical.py:849 held entity target position | `state.entities.get(target)` true position, alive | true state (the `_held_target_in_view` shortcut is the gated one) | position of a perceived or last-seen target |
| D21 | systems/strategic_systems/entity_target_objective.py:49 hold | true radius test and alive of the target | true state (spec: "entity_target_objective's hold") | holds while the target is perceived |
| D22 | domains/combat_engagement/phase.py:332 | `nearby_entities` r=10 then hostile candidates for the risk belief | not gated | `perceived_neighbours` |
| D23 | domains/combat_engagement/phase.py:194 | all living and active as witnesses of a real fight | true state | witnesses = those who perceive the fight; K4 |
| D24 | strategy/role_model_phase.py:49 | nearby, highest evolution_level (admiration) | not gated | perceived neighbours |
| D25 | domains/cooperation/providers.py:67-110 and cooperation/phase.py | partner candidates by radius or trust > 0.7 | true state | radius part moves; the trust part is memory (allowed) |
| D26 | ai/goals/adventure_scorer.py:311 | whole-world nearest non-monster body | true state | Item 4 (perceived or remembered): K5 |
| D27 | ai/goals/occupation_change_scorer.py:47 and ai/coming_of_age.py:81 | whole-world headcount per role in region | true state | Item 4: K5 |
| D28 | systems/world_systems/groups.py:199 | group leader's task target as the shared target | reads intent, but a group-member channel | K1 |
| D29 | observability/run_ledger.py:334 sampler | `perceived_hostiles` (D3) | follows D3 | the same query (ticket scope 4) |

## A rows: allowlisted, with the reason (not decisions)
| # | site | why it is not a decision read |
|---|---|---|
| A1 | engine/domain/{core,combat,skill,aoe}_actions.py (`neighbor_view` target lookup by id) | action resolution by an already-chosen id; legality arbitrates |
| A2 | engine/legality.py:114-116, 481, 576-598 | adjacency / occupancy / flanking geometry of an act in progress |
| A3 | engine/combat.py:125, 489 | bond synergy of adjacent allies; splash damage victims (resolution) |
| A4 | engine/candidate_selector.py:96, 127, 272, 335-353; pipeline_phases/movement.py (position_index, swaps, tracked-target follow) | movement execution of a held decision; `_adjacent_hostile` already gates through `perceived_hostile` (its `is_engaged` is D10) |
| A5 | engine/hostility.py:112 `is_feeding_kill`, felt_swing.py:32, movement.py:540 | after-the-fact accounting of a typed hit or kill |
| A6 | engine/lodging.py, biological_needs.py, scheduler, executor, apply*, checkpoint*, kernel | lifecycle, scheduling, persistence; no choice |
| A7 | engine/tactical_rest.py:128, ai/goals/opening_steps.py:112 | kind of a carcass's original body: place read (Item 4, KNOW-05) |
| A8 | systems/strategic_systems/{belief,work_queue,blocker_lifecycle,redirection}.py whole-entity passes | own-entity iteration, not another body |
| A9 | engine/need_paths.py:80, economy/*, world/* (spawn, ecology, reproduction) | reporting / generation / build-time |
| A10 | engine/tactical.py:352, 563, 584-587 (group leader / allies) | group-member reads of true hp, task: ruled in K1 |

## K rows: flags to rpg-planner (misfits)
- **K1 Intent reads beyond `_coming_for`.** Spec item 5 names only `_coming_for`, but the catalog text says a subject can "never read the other's intentions (its task or target)". D7/D8 (need_yields) are in scope per rpg-planner (the spec omits them: flag to the designer). D10/D11 (`combat_engaged`) and D28 and the tactical.py ally/leader task reads (A10) read intent too. The plan covers D7-D11; D28/A10 stay allowlisted as the group channel until a ruling (a group member's intent is told, not seen).
- **K2 Corpses.** `perceives` returns False for a dead body, but `evaluate_salience` (D17) and the saliency filter handle corpses (grief for a dead ally, low saliency). Needs a ruling: do corpses ride `perceived_neighbours` (as a dead-body signal) or the Item 4 place path.
- **K3 D18.** The whole-world scan is an optimisation gate for D15; the plan drops the scan and runs salience on perceived neighbours.
- **K4 D23 witnesses.** A fight's witnesses are everyone alive; moving to "those who perceive it" is a behaviour change to the information model (Item 4/5 boundary).
- **K5 D26/D27 are Item 4 (perceived or remembered).** Allowlist them in 3b with a ticket-id comment; do not move them here.

## Difference from the 11-25 shape (25 rows + P1-P9)
This list has 29 D rows + 10 A rows, so the counts are not comparable one for one: the old list counted body-read statements; this one counts decision SITES and splits the shared helper once. Reasons for the gap: (a) 02a landed, so `relation()`-based sites (D19, D4) are already gated and are listed only for the missing top-k; (b) four task-intent reads the old shape had as one row are D7-D11 here; (c) the place-reads P1-P9 are KNOW-05 (Item 4) and appear only as A7/K5; (d) rows 13/P7 (intelligence) moved: `_threat_resolved` now sits behind `project_switch_rules.env.threat_resolved` (D13, K2/K3 changes), and the death block is `_apply_death` (no body read there).

## Perf note (non-functional, not a budget)
`perceived_neighbours` adds one gate call per neighbour inside the 10-tile radius before saliency, instead of after. Expect a small rise per tick; the own-job run reports wall time per tick base vs fix from its existing timings; a clear slowdown goes to rpg-planner as a FLAG.
