---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS
artifact_type: test_plan
tags: []
---

# Test plan

Written before implementation (2026-11-30, rpg-implementer-3); nothing run. The six splits are the designer's (ab05828b), each of which must FAIL on the mutant that removes its own condition. Unit file (name chosen at write time under tests/unit/engine/), subject: a cautious body (high safety drive) with a perceived hostile in a position where `retreat_destination` returns None or its own tile (cornered, or every candidate refused):

| # | scenario | expectation | mutant that must fail it |
|---|---|---|---|
| 1 | struck (a hostile in `hostiles` is in `last_hit_attackers`, hit within the window) and cornered | the branch is NOT taken: no SAFETY_PRESSURE_RETREAT task and no own-tile target; the decision is what the next branch gives | drop the "attacked recently" condition (the old hold returns) |
| 2 | unstruck and cornered | the hold, unchanged (SAFETY_PRESSURE_RETREAT on the own tile) | drop the "attacked recently" test so any cornered subject falls through: this case fails |
| 3 | struck by a body that is NOT in `hostiles` | the hold | take any attacker, not only those in `hostiles` |
| 4 | own-tile destination (the away point clamps onto the own tile) | treated as no destination: with a struck hostile, falls through | drop the own-tile test (only None counts) |
| 5 | a real destination, struck | still flees (SAFETY_PRESSURE_RETREAT with the destination) | take the fall-through whenever struck |
| 6 | the hit is older than the window (ATTACKED_RECENTLY_WINDOW_TICKS) | the hold | drop the window |
Controls: a living body with a clear destination keeps its move (5); the panic branch is unchanged (a panic test stays as it is).
Kernel (only if the read shows (a) on the scenario): the read's scenario, at the tick, shows the subject no longer under a held own-tile flight.
Gates after the fix: tests/mechanic_scenarios, the touched domains (tests/unit/engine tactical, flight and destination tests), tests/architecture and the checkpoint/digest tests by name; kernel pins: any moved output reported with its cause; a repin is an owner ask.
STRAT or combat_movement parity row and the divergence (Intentional Gameplay Change) are written with the fix.
