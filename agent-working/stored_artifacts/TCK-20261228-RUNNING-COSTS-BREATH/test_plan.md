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
| ticks a tile, running | person 1, orc 1.2, troll 1.4, person at full load 1.4 |
| a running tile | 6 stamina; a walking tile 1; a wolf never runs |
| a body weak from hunger walks a tile every tick for 100 ticks | its stamina does not fall (the law, not the number) |
| the starving spider and the plant eater, same start and seed (the hunt project grid) | the spider strikes it within the test's 300 ticks |
| 100 plain tiles walked by a person | no downward trend (a full body stands at 98 right after a step) |
| the same, weak from hunger | lower |
| running from 100 | a person is out of breath after about 22 tiles |
| out of breath | entered below 10, still held at 29, gone at 30; the event once each way |
| skills | none offered or legal while out of breath; again at 30 |
| attack of a tired body | full |
| endurance 5, 15, 3 | 100, 150, 100 |
| a larger maximum | current stamina unchanged |
| `choose_gait` | more danger runs longer; gain 0 never runs; out of breath never runs |
| a person fleeing on a road | walks: no time to gain |
| a held chase between two decisions | runs on, weighs each tile, walks when it is no longer worth it |
| new target or mode without haste, cleared target | haste 0 |
| re-affirmed target; step, yield, failure updates | haste kept |
| a merged earlier haste and a later new target | haste 0 |
| chase by intercept | runs like a pursuit |
| keep away, kiting, bracketing, walk to prey | haste 0 |
| a level | the new maximum, and full |
| compiled, spawned, born, rebuilt body with endurance 15 | 150 of 150 |
| a swap | both take walking time and price |
| digest | two worlds differing only in stamina differ |

## Scenes (real kernel, default flags, each with a control that only walks)
- **Pursuit:** a person hunts a small plant eater. It gets away at first, runs out of breath, is caught. Control: neither runs.
- **Retreat:** a hurt goblin flees an orc; who runs out of breath and how it ended. A wolf chasing a person never tires.
Report for each side: tiles, stamina, who ran out, the end.

## Host
Unit engine, movement, combat, core, content, observability; integration kernel; all scenes; architecture; type check. Hashes and golden files move once.
