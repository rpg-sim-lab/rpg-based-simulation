---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

Before every blow a body picks the one that hurts this enemy most: a ready skill, or the plain blow. Second of four changes, after `TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT` and before `TCK-20261227-SKILLS-BY-NATURE-AND-NEED`. Only heroes have skills yet, so it can be watched on few bodies.

## Shape

- **New `src/engine/blow_choice.py`**, reading only:
  - `Blow`: the skill row or none, its attack, its reach.
  - `known_blows(entity)`: the plain blow and every blow skill the body knows. It asks nothing about a target or a tick.
  - `blows_ready(blows, state, entity, target)`: those whose own reach holds the target, that the body can afford, and that have rested **by the tick the swing lands**.
  - `hardest_blow(blows, defence)`: the one with the most damage against that defence, **a number**. The plain blow wins a tie, then the lower skill id. None when the list is empty.
  - Three functions, because the judging of a fight (`TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE`) asks the first and the last with the defence it *believes* the enemy has, before any enemy is in reach.
- **The damage sum is a function of two numbers,** attack and defence, beside `calculate_damage`, which calls it. No second copy of the formula.
- **Affordable is asked when the blow is chosen,** with `StaminaService.can_use_skill`, the same question the execution asks. The comparison written by hand in the tactical code goes. Stamina lost while the swing is held is met by the execution: one refusal, and the next choice sees the truth.
- **A body that knows no blow skill** gets its plain blow at once, before anything is built.
- **The tick it lands:** `state.tick + ceil((100 - readiness) / readiness_speed)`, and now when it is ready. A body slowed by hunger lands later, so a skill is never still resting when it lands.
- **The held swing carries the choice.** `held_swing_update` takes the blow and queues `SKILL` with the skill's id, or `ATTACK`. The reason `HOLD_BETWEEN_BLOWS` stays. The ready case and the held case use the same blow, chosen once.
- **Reach has one home.** `effective_attack_range` and `verify_attack_legality` take an optional reach, the body's own by default. The skill's blow passes `skill.range`, and `swing_target_left` asks the same function instead of a plain distance. Weather then counts for skills as for plain blows, and never takes a neighbour out of reach.
- **Data:** the three blow skills rest 60 ticks. The comment block says what that means: about six blows at ordinary speed; and `range` now counts in both directions.
- `pick_highest_power_skill` goes, with its tests rewritten on the new function.

## Steps

1. The scenes and the crossing-point row, red.
2. Reach as one argument in `legality.py` and `combat.py`.
3. `blow_choice.py`; `tactical.py` and `tactical_hold.py` use it; the old picker goes.
4. The rest times.
5. Chapter 02, section 5.5 is rewritten in plain words: which blow, when it is asked, the tie. Section 7's hold paragraph: the held swing may be a skill.

## Not in this change

Weighing the cost, the finishing blow or combinations (part 2b). A body does not keep a distance because of a longer skill: when that skill rests, it closes in. The scheduler's wake tests go on asking the body's own reach; the only first user of a longer reach (the spirit, 2) already has it as its own.

## Hazards

- The choice runs for every body in a fight, and now on each hold as well: no legality check per skill, only reach, stamina and rest; one full check for the blow chosen. Give one tick-time figure, before and after, for a scene with many fighters.
- `learned_skills` is a set. The result must not follow its order.
- A held `SKILL` goes through `_held_intent_forbids`, `swing_is_over` and `swing_target_left`. All three know the word already; the test of the hold must cover it.
- Kiting reads the body's own range. Leave it.
- A refused skill costs 10 readiness. If the scene shows refusals for `SKILL_ON_COOLDOWN`, the landing tick is wrong: mend the sum, never add a tick of slack.

## What moves

Fights of heroes: more skill blows in long fights, no skill on every blow at the start. A body with reach 1 and a rested skill of reach 2 stands at two tiles for up to about ten ticks instead of closing in. Outcomes shift; listed, not tuned.

## Shared mechanism

`blow_choice` is the one way to choose a blow. Users to come: the judging of a fight, natural strikes, later the weighing of cost and combinations. It knows no kind, role or skill name.

## Revert

Revert the PR. Nothing is stored; rest times already saved on a body run out.
