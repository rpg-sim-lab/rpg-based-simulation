---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE
artifact_type: plan
date: 2026-12-29
tags: [combat, cognition]
---

# Plan

A body stands for its side as strongly as its kind helps. Today a seen wild attacker of one's own side is fought at the full engage motive whatever the help value (`defend_weight`), so a kind that never helps still fights for a neighbour.

Design-fit: FIT, conditions 1 to 7 in the ticket's Scope. Condition 6 is met for every shipped world (see the ticket).

## Steps

1. **The strength of standing for one's side, once.** `danger_reports.answer_weight(entity)`: help value times the life-stage answer factor; 0 for a body with no archetype. `reported_dangers` reads it instead of multiplying by itself (no value changes there). If importing `danger_reports` from step 3's module makes an import cycle, the function lives in `side_defence.py` instead, a leaf both can import; say so in the ticket.
2. **The reason, once.** `hostility.side_is_only_reason(entity, other, state)`: True when `_answers_attacker` holds, `other` has not hit `entity` (the open fight record's `taken > 0`, or a hit within the engagement hold), and `other` is not prey (one of the two is always a wild creature here, so there is no faction verdict to ask). It asks no strength and names no kind. Ask `_answers_attacker` first: it is False at once for a body with no reports.
3. **The motive against a body, once.** `motive.engage_motive_against(entity, other, state)`: `engage_motive(entity)`, or `fight_wish(entity) * answer_weight(entity)` when `side_is_only_reason`. Both readers below use it, so the goal and the bid cannot disagree.
4. **The bid.** In `decide.py` the chosen body's motive is worked out where the candidate is built (`_Candidate` gains `motive`, 0.0 for a body not chosen) and `_strike_inputs` reads it; `_chosen_motive` keeps its hunger branch and otherwise asks step 3. Danger share and grudge stay as they are.
5. **The goal.** `CombatEngageScorer` takes the worth-engaging body with the highest motive, ties by nearest; a body with motive 0 is not offered; the score is that body's motive. With equal motives this is today's choice bit for bit. Keep one danger reading for all bodies, as `nearest_worth_engaging` does. That function has no other reader in `src`: change it in place, or replace it, but leave no unused one behind.
6. **Law text.** Chapter 04, "Defending one's own side" and the two limits lines that speak of low help values: a worker or a merchant no longer fights a wild attacker for a neighbour, a kind at 0 never stands for its side at any strength, self-defence is untouched, the change concerns wild attackers only. The divergence entry's text goes into the ticket, not into the divergences file (another change is editing that file; the planner adds it).

## What must not change

Relation and permission to strike; self-defence; a hunt; a fight with a faction enemy; the score of an answer to a report; any `defend_weight` value; the choice between bodies of equal motive.

## Shared mechanism

One reason, one strength, one motive, each with one home. A later reason to stand for another (a ward, an order, a parent) adds its own strength in step 3's function; nothing here is stored.

## Files

`src/engine/danger_reports.py` (or `side_defence.py`), `src/engine/hostility.py`, `src/engine/decision/motive.py`, `src/engine/decision/decide.py`, `src/ai/goals/scorers.py`, `src/ai/goals/present_threat.py`, chapter 04, tests. Not: anything under `src/content`, `data/`, `src/engine/access_audit`, progression, or the divergences file (another worker's change is there).

## Deviations (after the two reviews, rpg-planner's rulings)

- Step 3: for a side-only attacker the motive is the smaller of `engage_motive(entity)` and `fight_wish(entity) * answer_weight(entity)`, so the rule only turns the wish down.
- Step 2: returns False first for a body with no danger report. "Has taken health from me" is `FightRecord.hurt_by`, read by all three places.
- Step 5: `_engage_base` is removed; its one test reads the goal's score against `engage_motive`.
- Files: also `src/core/fight.py`, `src/engine/decision/strike_candidates.py`, `registries/mechanisms.yaml`, and comments and descriptions only (no value) in `src/content/schema.py`, `src/content/danger_settings.py` and two settings files under `data/content/`.

## Revert

Revert the PR. No saved data changes.
