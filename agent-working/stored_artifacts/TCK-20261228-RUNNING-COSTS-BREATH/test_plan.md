---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-RUNNING-COSTS-BREATH
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test Plan

Nothing here has been run.

## Unit
| Check | Expected |
|---|---|
| ticks a tile, running | person 1, orc 1.2, troll 1.4, wolf 1, person at full load 1.4 |
| a running tile | 6 stamina; a wolf 2; a walking tile 2 |
| 100 plain tiles walked by a person | stamina not lower than at the start |
| the same, weak from hunger | lower |
| running from 100 | a person is out of breath after about 22 tiles |
| out of breath | entered below 10, still held at 29, gone at 30; the event once each way |
| skills | none offered or legal while out of breath; again at 30 |
| attack of a tired body | full |
| endurance 5, 15, 3 | 100, 150, 100 |
| a larger maximum | current stamina unchanged |
| `choose_gait` | more danger runs longer; gain 0 never runs; out of breath never runs |
| a person fleeing on a road | walks: no time to gain |
| an update without a gait | walks |
| digest | two worlds differing only in stamina differ |

## Scenes (real kernel, default flags, each with a control that only walks)
- **Pursuit:** a person hunts a small plant eater. It gets away at first, runs out of breath, is caught. Control: neither runs.
- **Retreat:** a hurt goblin flees an orc; who runs out of breath and how it ended. A wolf chasing a person never tires.
Report for each side: tiles, stamina, who ran out, the end.

## Host
Unit engine, movement, combat, core, content, observability; integration kernel; all scenes; architecture; type check. Hashes and golden files move once.
