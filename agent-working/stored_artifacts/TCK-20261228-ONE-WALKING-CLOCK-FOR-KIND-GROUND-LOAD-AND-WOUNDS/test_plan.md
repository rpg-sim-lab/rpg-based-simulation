---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test Plan

Nothing here has been run. Expected values are worked out from the plan's rows.

## Unit
| Check | Expected |
|---|---|
| ticks for a tile, plain | wolf 1, human 1.25, orc 1.5, troll 1.75, slime 2 |
| 8 plain tiles by a human | the ninth step may begin at tick 10, not 8 and not 16 |
| troll on a road | 0.875, one tile a tick |
| injured human on a road and on plain | max(0.625, 1) x 1.4 = 1.4; 1.25 x 1.4 = 1.75 |
| load share 0.22, 0.25, 0.625, 1.0, 1.5 | 1.0, 1.0, 1.2, 1.4, 1.4 |
| capacity: human strength 5, human 15, goblin 5, troll 5, strength 3 | 50, 80, 35, 80, 50 |
| a worn armour is counted once | weight 8, not 16 |
| a species row without `walk_ticks` | refused at load, naming the kind |
| item weight: own number wins over its sort; a changed sort number moves the item | yes |
| a derived stat change (agility, worn armour) | does not move the gate |
| `is_walking` in the middle of a seven tick step | true; false one tick after it ends, outside the window |
| estimates | a slower body feels a far meal earlier; pace 1.0 gives the old numbers; an estimate through a shift's ticks is not multiplied by the pace |
| started first: carried 4.25 against 4.75 at tick 5 | 4.25 wins although its id is higher |
| a newcomer against one that has waited 3 | the waiting one gets the tile |
| an old count of 500 against one that has waited 6 | equal credit, the clock and then the id decide |
| waited 6 and has just planned anew | keeps its credit |
| a column of two, the follower started earlier | both move on, none stands more than a tick |
| equal start | the lower id wins |
| a refused step | stamina, step time, moved stamp, region, last position and back-and-forth count as before the step; waiting count one higher |
| a refused step in the tick of a blow | the blow's stamina stays paid |
| a refused push aside | no stamina given back |
| armour worn by a rebuilt survivor with no bag | weighs 8 |
| a saved `move_cost` of 11.9 | 10 after the next derivation |

## Scene (real kernel, default flags)
A wolf, a troll and two people walk the same number of plain tiles, one person carries 40. Expected ticks for 20 tiles: wolf 20, person 25, loaded person 20 x 1.25 x 1.293 = about 32 to 33, troll 35. On the road an unloaded wolf, person and troll go equally fast (at most one step a tick), so the road part compares only the load: 0.625 to at least 1, times 1.293 = 1.29 a tile. Control: the loaded person with an empty bag arrives with the other. Second row: two bodies of different kinds want one tile; the one that started first has it, whichever id it has. Red on the code before the change.

## Runs on the host
Unit engine, movement, content, core, progression; integration kernel and worldassembly; all scenes; architecture; type check of the changed files. State hashes and golden files move: the walk of every body changes. Verify only that the change is the walk, then re-pin with the reason.

## Before and after
One daily world, one day, seed 42, before and after: tiles walked, meals, hunger over the line, finished work, deaths by cause. For the PR body, no target.
