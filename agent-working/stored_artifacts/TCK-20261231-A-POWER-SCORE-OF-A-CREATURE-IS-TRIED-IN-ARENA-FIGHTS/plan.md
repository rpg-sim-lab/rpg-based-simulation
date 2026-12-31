---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS
artifact_type: plan
date: 2026-12-31
tags: []
---

# Plan: a power score tried in arena fights (first test)

## 1. The arena (`tools/rpg_measure/power_score/arena.py`)
1. Two bodies side by side, walls around, daylight, fed and rested, plenty of nothing else. Real kernel, default flags, no replay. The run ends at the first death or at a tick limit (start with 2,000).
2. Both stand and fight. If a body may still decide to flee or to stop, find the smallest staging that keeps it in the fight (walls, a high bravery, an enemy it knows). Never write an own damage, readiness or graze rule. What still differs from "only the fight" is listed in the output and on the page.
3. One row a fight: the two body names, side, seed, winner or "limit", ticks, health left of both as a share, damage dealt by both.
4. Seeds far apart (steps of 20,000).

## 2. The bodies (`bodies.py`, a table in data form)
1. Five kinds (human, wolf, goblin, orc, and one large one: troll or dragonkin) at levels 1, 5 and 10: 15 bodies. Levels grow through the game's own level-up code with a fixed seed.
2. Fifteen more: three of those bodies (weak, middle, strong), each with one final stat raised by half: health, attack, defence, quickness; and graze set to 0.2. One stat each, so its weight can be told apart.
3. The sheet of a body: largest health, attack, defence, quickness, graze chance, reach, largest stamina. Reach and stamina are only listed.

## 3. The fights
Every pair, both sides, five seeds: 435 pairs, 4,350 fights. First time 20 fights; if all would take longer than 40 minutes, lower the seeds to three, then two, never the pairs. The tool takes a part of the pairs (`--part 1/2`) so that two jobs can share the work. A pair whose first four fights are all won by the same body with more than half its health left needs no more.

## 4. The fit (`fit.py`, plain Python, no new package; numpy only if the environment has it)
1. Win chance of A over B = logistic of the sum of weight x (input of A - input of B). For the product formula the inputs are log(health), log(attack), log(1 + defence), log(quickness), -log(1 - graze). For the plain sum they are the plain numbers. For `true_power` one weight on the difference of its logarithm.
2. Six bodies are kept aside, chosen by a fixed rule before the fit: every fifth body of the table in its written order. The fit sees only fights without them. A small ridge term keeps a weight finite.
3. A fight that ended at the limit is no win; it is counted and left out of the fit.
4. Output, as data and as a page: the weights scaled so that half the score loses 95 of 100; score and rank per body; for each of the three scores the wrong winners on fights with a kept-aside body, for gaps under 5%, 5 to 20%, over 20%; the ten worst misses with both sheets; circles A beats B beats C beats A.
5. The goal set before: at most 10 wrong in 100 where the scores differ by a fifth or more; near-equal scores win 40 to 60 of 100. If missed: by how much and where. No second fit to make it look better.

## 5. Tests (`tests/tools`)
The fit finds known weights again from made-up fights; the kept-aside bodies are not in the fit; a fight at the limit is not a win; sides swapped give the same winner count on made-up rows; bodies table has 30 different names and each raised body differs in one stat. One short real fight in a check of its own: same seed, same row.

## 6. Not in this change
Reading the score in the game; bodies that think; magic, skills, effects.

## 7. Design review
Not due: a tool, no record, field or seam of the game.

## 8. Changes made while building (run 1)
1. Entry scripts take no arguments (planner ruling 8): `run_trial.py`, `run_part_one.py`, `run_part_two.py` replace `--part`; `read_lines.py` reads printed lines from files.
2. Both bodies on the field are of the person kind with hostile factions; the sheet's own kind is used only for its level-ups. Walls already leave no way out.
3. The fight starts at dawn, so night falls after 1,200 of the 2,000 ticks.
4. The raised bodies are built on goblin-1, orc-5 and troll-5, written one stat after another, so each kept-aside raised body stands for a different stat.
5. A quickness-raised body gets more agility (the only source of quickness) and a lower base graze term, so graze stays.
6. Scaling "half the score loses 95 of 100" applies to the product and to `true_power`; the plain sum's weights are shown as fitted (a sum has no such scale).

## 9. Changed after the first full run (rpg-planner)
Fights are so decided that the planned scaling (half the score loses 95 of 100) gave scores of 10^28 and put every pair more than a fifth apart, so the goal could not fail and near-equal bodies were not tried. The score is now measured in attack: attack's weight is 1. The order of the bodies and the count of wrong winners stay the same. The page has a line over all fights, because each formula sorts fights into gaps by its own scores.
