---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

A skill blow counts for everything a plain blow counts for. First of four changes; the choice between blows and the natural strikes follow. Starts when the skills are in data.

## Shape

- **One resolution.** `resolve_attack` gets two optional arguments, the attack to strike with and the skill's id (the reach comes with the next change), with today's values as defaults. `resolve_skill_usage` becomes a call of it, so its tests stay. This brings the defeat count.
- **One place for what follows a landed blow.** The hunt step and the betrayal step move out of `execute_attack` into two small functions of the same module; `execute_skill` calls the same two.
- **One word for a blow at one body.** `SINGLE_TARGET_BLOWS = ("ATTACK", "SKILL")` in `src/core/combat_constants.py`. The `COMBAT_LOSS` event, `_killing_blow` and the reasons that end a held swing ask it. The other places that already write both words read it too, where they are touched anyway.
- **The skill on the record.** `FightBlow` gets `skill_id` (none for a plain blow). The fight mark of the review record gets `skills`: the skill ids of that attacker's blows on that victim this tick, left out when there are none.

## Steps

1. The scenes of the test plan, red.
2. The shared resolution and the two shared steps.
3. The action phase.
4. `FightBlow.skill_id` and the mark.
5. Chapter 02, "Skill Blows": one sentence, a skill blow brings all that a plain blow brings; its cost and its rest differ.

## As built

- `resolve_attack` keeps its signature: two more arguments break the code health limit of five. The resolution is `_resolve_blow(attacker, defender, state, strike)`, which both `resolve_attack` and `resolve_skill_usage` call. `resolve_skill_usage` takes `skill_id` in place of `is_lethal`, which no caller passed.
- The betrayal step is `defender_update`, which builds all of what a landed blow does to its victim. The skill copy also never applied the victim's grudge and bond (they stayed on `CombatUpdate.social_upd`, which no apply step reads); the shared function does.
- A skill blow now carries the plain blow's modifier trace and `is_lethal`, so its hit event can name a tactical modifier.

## Not in this change

Armour wear: a skill blow wears armour and a plain one does not; that stays, its own ticket decides it. Area attacks. Which skill is chosen.

## Hazards

- Keep the payload of a skill's refusal as it is (-10 readiness, not -50): the wait between tries is part of today's play.
- `FightBlow` is built in the area and group resolution too. The new field has a default; do not touch those.
- A hunt must not count twice: the action's proposal is stripped and applied once (`TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE`). Quest progress of a skill must pass through the same strip; the scene asserts exactly one.
- The mark is read by the daily report's tools: an added key, no changed one.

## What moves

State hashes of runs in which a skill lands. Today that is heroes only.

## Shared mechanism

None new: two copies become one.

## Revert

Revert the PR. Nothing is stored.
