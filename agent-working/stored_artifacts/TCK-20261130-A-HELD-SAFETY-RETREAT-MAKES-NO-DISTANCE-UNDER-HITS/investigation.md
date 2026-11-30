---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS
artifact_type: investigation
tags: []
---

# Investigation: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS

Written at close (2026-11-30): the read ran before the fix, but this artifact was not written before the work; it records what the executed read and the later checks found.

## Question
Why does a held SAFETY_PRESSURE_RETREAT make no distance under hits (two shapes: a body holding (41,32) from t132; bodies stepping between two tiles)?

## Executed read (main 56b538ac6; S9 #715 7272552120 and amendment 7272554713; script 973d46f3, launcher 4e5d009d; out_1, wrapped hash = plain hash ef6b18ec)
Class (b) for both newborns; rule (a) 0 ticks, rule (c) 0 ticks. A held ENTITY_MOVE runs no brain, and `arrived_in_area` ended KEEP_DISTANCE, FLEE_THREAT, AVOID_HOSTILE and PANIC_RETREAT on arrival but not SAFETY_PRESSURE_RETREAT (in FLIGHT_REASONS), so an arrived safety retreat never ended (designer ruling 9663f631).

## After the fix (executed on 05a8f3a2d and main 6d7b8f93c)
- Own-job read: on the fix head each newborn's first held move ends on arrival and the brain decides again; on main the same move stays held for 27 (newborn 39) and 23 (newborn 40) later states (bars i to iii fail on main, pass on the fix for the first move of each newborn).
- Campaign episode (wiring test, seed 42, 70 ticks): deliberate attacks 3 on main, 1 on the fix; a mutant without the new reason equals main at all 70 state hashes (designer verdict EXPLAINED 385b5a03). Why body 37's two attacks (ticks 23 and 63) are gone was not traced.
- Three-world kit (af253219, s42, 5000 t): final hashes identical to FC-1's own job in all three worlds.

## Not shown
Any effect on fights in real worlds; one seed throughout.
