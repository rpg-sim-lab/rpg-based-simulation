---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test Plan

Nothing here has been run.

## Unit
| Check | Expected |
|---|---|
| chance at agility 5, 15, 60 | 0.05, 0.15, 0.40 |
| 2,000 draws, agility 5 and 15 | near 100 and near 300, wide bounds, fixed seed |
| same seed, other seed | the same grazes, others |
| asleep, collapsed, stunned, out of breath | never |
| an unknown condition name | refused at load |
| damage 20 grazed, 2 grazed | 5, 1 |
| rounding | the share is applied before it |
| two blows of one attacker in one tick | two draws |
| gain at agility 5, 6, 15, 3 | 10, 10.2, 11.7, 10 |
| 1,000 ticks with a blow whenever ready | about 91 at agility 5 as today, 105 at 15 (100 if the leftover were cut) |
| a body compiled, spawned, born or rebuilt at agility 15 | graze chance and quickness right from its first tick |
| the last bed or meal, a quick body with the higher id | still goes by id |
| a body just grazed | judges the next blow at its full size |
| a cost and a bonus in one tick | the cost first |
| waiting 100 ticks | never more than one blow in store |
| bed bonus at 104 | stays 104 |
| two ready in one tick, 104 against 100 | 104 first although its id is higher |
| the page | shows at most 100 |

## Scene (real kernel, default flags)
A quick goblin and an ordinary orc against ordinary people of the same strength, over several seeds set far apart (neighbouring seeds share draws): the quick one is grazed more often and strikes more often in the same time. Control: both at agility 5. The record says "grazed".

## Host
Unit combat, engine, core, progression, content, observability; all scenes; simulation quality; architecture; type check. Golden files and hashes move: check that only grazes and readiness differ.
