---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN
phase: open
date: 2026-12-15
tags: [combat, cognition]
artifact_type: investigation
---

# Investigation

Written before Implement. Main at b18564299. Source reads are "inspected"; probe numbers are "executed" (monkeypatch only, no source change).

## Path (inspected)
- A held pursuit is `ENTITY_MOVE` with `task.payload.target_id`. The scheduler gives it a move item, not a brain item (`scheduler.py` `_critical_item`); it is woken only by a pressing need or an unengaged orthogonal hostile.
- A move item re-affirms the target's tick-start position (`executor.py` `_entity_move_updates`), so two bodies at (1,1) offset swap to another (1,1) offset.
- A woken brain's `PURSUE` carries `target_set` plus an `ENTITY_MOVE` task, so the body still steps on the wake tick.
- Anti-stalemate: `stale_ticks` +1 per emission, +5 on a repeated position, break above 10. The `BRACKETING` emission writes no `stale_ticks` and no `recent_positions`, so it resets the counter.
- The goal-lock branch (`GOAL_HYSTERESIS_HOLD`) returns the task unchanged before any tactical decision.
- `_target_in_attack_reach` uses `combat.range`; `verify_attack_legality` uses `combat.range * weather perception`.
- `notice_unengaged_hostile` returns None unless the pair is orthogonally adjacent.

## Probe q34 (executed): urban_political seed 42, 200 ticks
Longest diagonal streak without a hit, in ticks. Kit sha 33e8f7bf, output `/mnt/data2/rpg-measure/held-pursuit/probe_v1`.

| cadence | 14-18 | 16-20 | 16-18 | wakes |
|---|---|---|---|---|
| 0 (main) | 188 | 189 | 190 | 0 |
| 10 | 33 | 23 | 26 | 30 |
| 5 | 18 | 19 | 23 | 46 |
| 2 | 10 | 5 | 15 | 90 |

- Cadence 0 reproduces lane B's q28 (0 hits on these pairs).
- 14->18 lands 0 hits at every cadence.
- 15-30 has a 50-tick streak with both bodies standing still, on main and at cadence 10; 17-21 has one at cadence 2 (59). Not this lock; cause not traced.
- Two-body harness: main with held pursuits and engagement off first hits at tick 30, cadence 10 at 20, cadence 5 at 15.

## Probe q35 (executed): what each wake decided (approximate, a wake tick can coincide with a normal brain run)
| cadence | same PURSUE/INTERCEPT | same BRACKETING | goal-lock hold | STALEMATE_BREAK | ATTACK | no task update |
|---|---|---|---|---|---|---|
| 10 | 14 | 13 | 0 | 2 | 2 | 0 |
| 5 | 15 | 21 | 6 | 2 | 2 | 1 |
| 2 | 38 | 21 | 23 | 4 | 4 | 1 |

Hit counts per pair equal q34's, so the hit field is right. Kit sha 80d5cd1d, output `/mnt/data2/rpg-measure/held-pursuit/probe_v2`.

## Conclusion
A release alone does not meet "cadence plus one brain turn": the brain sees nothing that says the approach is failing, so it chooses the same step.

## Lane B evidence carried here (their copies may be deleted)
- q24: pairs 16/18, 16/20, 14/18 diagonal from about t10 to t199, 0 hits.
- q27: 2 bodies, held mutual pursuit, even distance locks 20 ticks; odd distance closes.
- q28: one held `ENTITY_MOVE` carried about 190 ticks with no brain, tactical or reflex re-decision; way-round counters cycle without tripping.

## Found during Implement (executed)
- With the engagement phase on, two identical fighters give each other the posture `avoid`: no blow even when adjacent (q38). The unit worlds run it off.
- The way-round give-up ends the two-body lock on its own after about 18-30 ticks, so the two-body tests judge "within a cadence", not "never".
- A position-then versus position-now motion test cannot fire under an even cadence (a swapping quarry is on the same tile at each wake).
- urban_political s42 200t as built (q40): 14<->18 11 ticks, 16<->18 13, 16<->20 20 (main 188/190/189), hits 0 -> 4/3/5; 15<->30 and 17<->21 stationary streaks identical on main.
- The restore per-tick digest and `bravery_quartile` tests fail on main too under one test order (q42): pre-existing, not from this change.
- Extractor pins: rows identical under two hash seeds; 34 moved in the lifecycle scenario (behaviour change).

## Give-up counters, measured at close (written at close, 2026-12-15)
q56 (urban_political s42 200t, main b18564299 vs head e4566e7c4, probe over `wayround_after_event`; q55 stopped on a probe defect and answers nothing): calls 174 -> 135; "target moved" resets 51 -> 10; 31 calls passed the step limit on the same 10 bodies with the same maximum (3) on both arms; body 18: 48 calls -> 4. Under F1 a count against a target that moves more than one tile restarts at 1 by design, so the way-round give-up cannot bound a pursuit of a moving quarry; this change bounds it by the brain re-decision. No change to `wayround_after_event`. Actual give-up outcomes not measured.
