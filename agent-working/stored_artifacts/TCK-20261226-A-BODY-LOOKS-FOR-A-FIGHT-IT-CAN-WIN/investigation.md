---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN
artifact_type: investigation
tags: [cognition]
date: 2026-12-27
---

# Investigation: a body looks for a fight it can win

Version 2, after `design_fit_review.md`. Files read only; nothing was run. Main side: worktree 12f5775a7 (main 99015241e). Search B: commit b95202a8c. "Inferred" marks what was not read directly.

## What a body remembers about foes today
| Record | Holds | Does not hold |
|---|---|---|
| `OpponentModel` (`src/domains/combat_engagement/schema.py:108`), at most 8 per body (`memory_store.py:27`) | strength, confidence, fight outcomes | any place |
| `DangerReport` (`src/core/cognition.py:370`) | the place of an attack on somebody | a foe that was only seen |
| `KnownPlace` | buildings, resource nodes, carcasses | bodies |

So nothing on main holds where a seen foe stood. Quests PR 2 states the same limit (its divergence 2.306).

## Which existing code answers each question
| Question | Function |
|---|---|
| How aggressive | `src/engine/body_drives.py:13 drive_of(body, "aggression")` |
| How brave | `entity.identity.personality.bravery` (0..1) |
| Child or elder | `engage_motive_life_stage_factor` (`decision_settings.yaml:49`) |
| Hurt | `wounded_health_share()` in `src/content/body_states.py` (0.70), used the same way at `src/engine/decision/danger_reading.py:157` |
| Can I win | `src/engine/power_judgement.py:45 judge_power(...).can_overcome`; a tie is a no; for an unseen body it reads neither hp nor company (lines 64-71) |
| May I attack, from memory | `src/engine/body_verdicts.py:247 _rated_hostile`: wild creatures exempt; the plan adds a read of it with no distance |
| Can I walk there | `propose_target` (`src/strategy/destination_suppression.py`) |
| Leave it alone after | `resting` (`src/strategy/errand.py`) |

## Findings that shape the plan
1. **Company is unread for an unseen body.** A foe judged too strong in its pack reads as beatable once out of sight. The band seen then must be kept too, but not the verdict: `can_overcome` also holds the observer's own wound and company (`power_judgement.py:73-85`), which change.
2. **Contextual enemies.** With no `distance` in the `RelationContext`, `is_hostile_compat` (`src/content_semantics/faction.py`) says yes only for a plain enemy. That keeps divergence 2.293: nobody walks over to start a fight with a contextual one.
3. **The faction-verdict list may only shrink.** `tests/architecture/faction_verdict_sites.yaml` pins the verdict calls. `are_entities_hostile` has no wild exemption, so it is the wrong read for a remembered body. `_rated_hostile` has one, and its row keeps its count; the new use goes in the row's reason.
4. **A kill and the engagement phase.** The phase works on the tick-start state (`src/engine/pipeline.py:339`), where a foe killed this tick still lives. It would write a new sighting of it after the kill is learnt. The phase must check the kill in `tick_update`.
5. **Foes only (decided).** A body hunts only from hunger 40 (`src/engine/appraisal.py:46`, `:104`). The hunger goal then bids at least 40, and this goal at most 36, so prey would be dead code. (That the hunger goal always has an open step then is inferred.)
6. **Ended projects are kept.** The capacity trim takes live projects only (`capacity_enforcement.py:83-94`), so rest can be read from ended records.
7. **`target_entity_id` must stay unset** on the walk: `entity_target_objective.py` ends an objective whose target body is not perceived.
8. **A read of `state.entities` in `src/ai/goals`** needs a row in `tests/unit/engine/test_decisions_read_bodies_through_perception.py`.

9. **The selector can return a body the actor does not perceive** (`engagement_candidates.py:43-48`, a recent hit), and the phase loop has no sleep check. A sighting written there would leak a live position, hence `sees`.
10. **It also returns wary and threatening bodies.** Writing only for attack targets would keep an old place while the body looks at the other somewhere else.
11. **Foes in view:** `perceived_neighbours` stops at 5 bodies (`perceived_neighbours.py:32`), so a sixth visible foe would count as out of view. The plan uses `uncapped_perceived`.
12. **The design's home for this is C4's `BodyBelief`** (`cognition_milestone_design.md:417-421`). Its three fields map one to one, so the move is cheap behind `last_sighting`.

## Writers of `opponent_stats`
All go through `store_opponent_model` (`memory_store.py:54`):
- `phase.py:140`: a witness of a fight;
- `phase.py:428`: the one nearest body, every tick;
- `learning_outcome.py:96`: after a kill or an escape, earlier in the same tick. The phase reads that result through `_read_through_cognition`.
`CombatLearning.learn` (`learning.py:93`) builds a new record, so a new field is lost unless it is carried.

## Overlap with open branches (diffs read)
| Branch | Verdict |
|---|---|
| Search A c6dc41a2b | needed first (search B contains it) |
| Search B b95202a8c | needed first, same lines: `ErrandActSpec` table in `errand.py` |
| Gather fd9d4ad0d | independent. No "takes up a foe or prey seen on its way" was seen in its diff |
| Quests PR 2 bea4a7f0d | not needed first; same lines in `goals/__init__.py`, `GoalKind`, `activity_settings.yaml` |

## Hazards
- Only the nearest appraised body is recorded each tick.
- A foe killed out of sight is walked to once. A foe removed from the state gives no bid.
- `opponent_stats` evicts by salience, so a routine sighting can be dropped early.
