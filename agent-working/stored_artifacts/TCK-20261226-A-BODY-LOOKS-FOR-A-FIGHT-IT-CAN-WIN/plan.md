---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN
artifact_type: plan
tags: [cognition]
date: 2026-12-27
---

# Implementation Plan — TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN

Version 2: takes in all eight findings of `design_fit_review.md`.

## Summary
A body remembers where it last saw a body it judged, and how strong that body looked. A new goal, `SEEK_FIGHT`, bids aggression x bravery for a walk to where it saw a foe it can beat. The walk is an errand of a new act and ends on arrival. The existing fight goal alone scores the fight.

**Foes only, no prey** (rpg-planner's decision): a body hunts from hunger 40, where the hunger goal outbids this one (at most 36).

Start from main with search B (b95202a8c) in it. Line numbers without a branch name are main 99015241e. One PR, two steps, one 90-minute sitting each; step 1 has no reader, so it does not ship alone.

## Steps

### Step 1 — The body remembers where it saw a body
**Files (8 in src):** `src/core/cognition.py`, `src/domains/combat_engagement/{schema,memory_store,phase,learning_outcome}.py`, `src/engine/{engagement_candidates,pipeline,checkpoint_fields}.py`
**Change:**
1. `cognition.py`, beside `DangerReport` (`:370`): frozen, slotted `BodySighting(place: Tuple[float, float], tick: int, band_seen: int)`. The three fields are the design's `last_seen_place`, `last_seen_tick` and `band_seen`.
2. `schema.py:108`: `sighting: Optional[BodySighting] = None` as the LAST field of `OpponentModel`. A plain import is safe: `cognition.py:24` imports this schema only under `TYPE_CHECKING`.
3. `memory_store.py`, three functions beside `opponent_subject_key` (`:30`):
   - `last_sighting(entity, body_id: int) -> Optional[BodySighting]`: the ONLY way any reader gets a sighting;
   - `subject_body_id(key) -> Optional[int]`: the inverse of `opponent_subject_key`;
   - `sighting_after(prior, seen=None, died=False)`: None when it died, else `seen`, else the prior record's. All three writers use it.
4. `engagement_candidates.py`: `sees(actor, target, state) -> bool` = not `is_asleep(actor)` (`sleep_debt.py:79`) and `perceives(actor, target, night=..., tick=...)` (`body_verdicts.py:40`). Hand it in at `pipeline.py:339` as `sees=sees`, beside `judge`. In `phase.py` it is a required keyword with its own Protocol, like `PowerJudge`.
5. `phase.py` main loop: keep `judge(actor, target, state)` (`:385`) in a variable. The record at `:428` takes `sighting_after`:
   - not `sees`: the prior sighting, whatever else is true. `select_engagement_candidate` can return a body that was only felt (`engagement_candidates.py:43-48`);
   - seen, and `tick_update` holds a blow on the target with `outcome_kind` in `TERMINAL_COMBAT_OUTCOME_KINDS`: died. The state read here is the tick start, where the killed body still lives;
   - seen: `BodySighting(target position, state.tick, judgement.perceived_band)`, for EVERY appraised body, not only an attack target.
6. `phase.py:140` (witness): the prior sighting. `learning_outcome.py:91`: died for `WON_EASY` and `NEAR_DEATH` (`:59-60`), else the prior sighting.
7. `cognition.py:516`, `CombatMemory.to_canonical_dict`: `"sightings"` (key -> place, tick, band_seen, keys sorted), only while some record holds one, as `dangers` does at `:560`.
8. `checkpoint_fields.py`: a `FieldRule` for `sighting`, `record="OpponentModel"`, fill None, with an iterator over every body's opponent records.

**Other writers:** the three sites above are all of them; all use `store_opponent_model`. Learning runs earlier in the tick and the phase reads its result. No write is added, but the hash now moves every tick while an appraised body is in view.
**Do NOT touch:** `estimated_power`, salience, the bound of 8, `judge_power`, `select_engagement_candidate`.
**Verify:** test_plan, step 1 list.

### Step 2 — The goal, the act and the numbers
**Files (8 in src):** `src/content/schema.py`, `src/core/{decision_bids,strategic}.py`, `src/strategy/errand.py`, `src/engine/body_verdicts.py`, `src/engine/foe_sightings.py` (new), `src/ai/goals/__init__.py`, `src/ai/goals/seek_fight_scorer.py` (new). **Others:** `data/content/strategy/{decision_settings,activity_settings}.yaml`, `registries/mechanisms.yaml`, `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md`
**Change:**
1. Numbers, in `decision_settings.yaml`, `DecisionSettingsDefinition` (`schema.py:833`) and `BidRules` (`decision_bids.py:16`): `seek_fight_bid_per_pull: 60`, `seek_fight_reach_tiles: 30`, `seek_fight_forget_ticks: 1200`, `seek_fight_spent_tiles: 5`. The yaml header says what each means and that none is measured. `activity_settings.yaml`: `seek_fight: {active: 1.0, rest: 0.2}`.
2. `strategic.py`: `GoalKind.SEEK_FIGHT` and `ErrandAct.SEEK_FIGHT`, both `"seek_fight"`.
3. `errand.py`, a row in `ERRAND_ACTS` (search B `errand.py:87`), `moving` and `marks_cells` False:
   - `present`: `last_sighting(body, subject_body_id(objective.target))` exists and its place equals `objective.target_position`. Seen elsewhere ends the walk `PLACE_GONE`; no chase;
   - `on_the_way`: `REFUSED` when hp / max hp is below `wounded_health_share()`;
   - `at_place`: `ARRIVED`.

   Also `visited_since(body, act, place, tick, tiles)`: an errand of `act` ended `ARRIVED` at or after `tick`, with its `target_position` within `tiles` (Manhattan).
4. `body_verdicts.py`, after `faction_hostile_in` (`:237`): `faction_hostile_from_memory(entity, other)` = `_rated_hostile(entity, other, RelationContext(combat_engaged=False), None)`. Wild creatures are exempt, and with no distance only a plain enemy counts, which keeps divergence 2.293.
5. `foe_sightings.py`, `remembered_foes(entity, state)` returns (body id, place, tick). Empty when the entity is wounded. For each held record: `last_sighting` is younger than `seek_fight_forget_ticks`; the body is in `state.entities`; it is not in `uncapped_perceived(entity, state)` (a foe in view belongs to the fight goal); `faction_hostile_from_memory` holds; and, with `j = judge_power(entity, body, state)` asked now, `j.own_band > max(j.perceived_band, band_seen)`.
6. `seek_fight_scorer.py`, `SeekFightScorer`:
   - bid = `seek_fight_bid_per_pull` x `drive_of(entity, "aggression")` x bravery x `engage_motive_life_stage_factor[life_stage]`. No bid or no foe: 0;
   - a live record of the kind (`same_kind_record`) whose foe is still in the list bids that same target, as `_held_bid` in `curiosity_scorer.py`;
   - else leave out a place already reached (`has_arrived`), beyond `seek_fight_reach_tiles`, `resting`, `visited_since` its sighting within `seek_fight_spent_tiles`, or refused by `propose_target`. Nearest wins; a tie goes to the lower body id;
   - `GoalScore` with `target_id=opponent_subject_key(id)`, `target_pos`, `errand_act`, `metadata={"obj_kind": ObjectiveKind.REACH_LOCATION}`. Never `target_entity_id`: it would end the walk at once.

   Register it in `goals/__init__.py`.
7. Docs: ch04 §13.6 (the sighting) and §16 (goal, act, ends); divergence 2.314. ch04 states these limits: only the nearest appraised body is remembered each tick, so a weak foe behind a stronger one is not; a passive sighting has low salience and goes early when a ninth body arrives; for a foe already fought, the power judgement reads its live true power even unseen.
8. Pins and registry:
   - `mechanisms.yaml`: bind `foe_sightings.py::remembered_foes` and `SeekFightScorer` under `errand_step`. Take the `unbound_files` number from the check.
   - `test_decisions_read_bodies_through_perception.py`: add `src/engine/foe_sightings.py` to `DECISION_PATHS`, and an `ALLOWED` row with `functions={"remembered_foes"}`: "a remembered foe: its identity for the hostility read, and judge_power, which for a foe already fought reads its live true power even unseen (existing limit)".
   - `faction_verdict_sites.yaml`: the `_rated_hostile` row keeps its count; its `reason` gains the new use from memory. Say so in the PR.

**Do NOT touch:** `CombatEngageScorer`, `_bodies_it_may_fight`, `engage_motive`, the curiosity goal, `resting`, `rest_ticks`.
**Verify:** test_plan, step 2 list.

## The numbers, worked (floor 20)
| Body | Bid | Outcome |
|---|---|---|
| Villager, aggression 0.3, bravery 1.0 (the most possible) | 18 | never goes |
| Guard or raider, aggression 0.6, bravery 0.9 | 32.4 | goes; beats a guild visit (25), loses to hunger 40 |
| The same at bravery 0.5 | 18 | does not go; the line is 0.56 |
| Child raider, bravery 0.9 | 6.5 | never goes |

## Seams others may use
`last_sighting` (place, tick, band of one body, or None), `sees`, `faction_hostile_from_memory`, `remembered_foes`, `visited_since`. **C4 (BodyBelief) moves the sighting out of `OpponentModel`, with a checkpoint upgrade;** readers behind `last_sighting` stay as they are. The agreed-helper plan must treat None as normal: friends, neutrals and farther foes have no sighting. Do not widen `opponent_stats` for it.

## Scope Guards
No prey, hunting parties, quest targets, ambitions or plans. No new right to attack. No chase. No kind names in code. No reading of an unseen body's live position, hp or life.

## Dependency Map
Search A, then search B, merge first. Step 2 needs step 1. Quests PR 2 touches the same goal lists; whichever merges second keeps both rows.

## Acceptance Criteria Map
| AC from ticket | Steps | Test |
|---|---|---|
| Brave, whole body walks to where it saw a weaker foe and fights | 1, 2 | scene 1 |
| A hurt one does not | 2.3, 2.5 | scene 2 |
| A villager does not | 2.1, 2.6 | scene 3 |
| Nobody attacks somebody it may not attack today | 2.4 | scene 4 |
| PR says more deaths in the wild are likely | PR body, with a `Watch: ... Wrong if: ...` line | by eye |

## Anti-Drift Notes
- `band_seen` is what was seen, never a verdict: the observer's own wound, level and company are read now. It is kept because an unseen body's company is not read.
- One sighting gives at most one walk: forgotten after 1200 ticks, while the foe rests for 2400. Several foes at one spot give one walk.
