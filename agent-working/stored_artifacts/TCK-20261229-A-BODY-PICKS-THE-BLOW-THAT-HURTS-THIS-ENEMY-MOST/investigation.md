---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 and on the skills-into-data branch (b5c0417781). Nothing was run.

## A skill lands only as the first blow of a fight

This is new, and no rest time can mend it.

- The body chooses a skill only while a plain blow is legal, and that needs full readiness (`tactical.py`, the branch under `is_attack_legal`).
- After a blow its readiness is near 0. The swing is over, so the brain runs on the next tick, still far from ready. It then queues a held swing (`held_swing_update`), and that is always the plain `ATTACK`.
- The held swing is no brain work. It waits and lands at readiness 100 as a plain blow. The brain runs again only after it.
- So the choice is asked when a body arrives ready: on the first blow, or after a hit from someone else, a pause or a new target.

"A skill about once in six blows" needs the held swing to carry the choice.

## The other facts

- `pick_highest_power_skill` takes the largest power number. With the numbers of today, from an attack of 18 up it takes Fireball (attack + 9 at intelligence 5) over the better Power Strike (attack x 1.5).
- Reach is checked twice against the body's own range: when choosing, and in `resolve_skill_usage`. A skill's `range` can only shorten.
- Three places measure reach: `verify_attack_legality` through `effective_attack_range` (weather counts), the choice (plain distance), and `swing_target_left` (plain distance).
- Damage is `int(a * a / (a + 2d + 1))`, at least 1. It never falls when `a` grows. So for one body and one enemy the order of the blows is the order of their attack; only rounding can make two equal. High ground, flanking and the like multiply every blow of the body alike and need not be asked here.
- A body regains `readiness_speed` a tick, 10 at agility 5. From readiness `r` the swing lands `ceil((100 - r) / speed)` ticks later, or later still when it is starved, never sooner.
- Six blows at the ordinary speed are 60 ticks. The rest times of today are 3 to 5 ticks.

## What a skill adds

| | attack | plain on defence 4 | skill x 1.5 | skill x 2.0 |
|---|---|---|---|---|
| wolf | 12 | 6 | 12 | 17 |
| orc | 18 | 12 | 20 | 28 |

One such blow in six adds about 17% (wolf, x 1.5) or 22% (orc, x 2.0) over a long fight.
