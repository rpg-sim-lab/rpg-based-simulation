---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS
artifact_type: report
date: 2026-12-31
tags: []
---

# A power score tried in arena fights

Fights: 2466; without a winner: 0; marked (moved, stopped or levelled): 0.
Fitted on 1596 fights, checked on 870 fights with a body kept aside: goblin-1+quickness, orc-1, orc-5+attack, troll-10, troll-5+graze, wolf-5.

## What stays switched on during a fight

- wounds from hard blows (they lower attack, defence and largest health)
- stamina and running out of breath (no graze while out of breath)
- hunger and sleep debt, which rise over the fight and weaken blows past their lines
- the calendar: the fight starts at dawn and night falls after 1200 ticks
- natural healing and every other passive step of a tick
- the body's own decisions (it may hold back a blow; walls leave it nowhere to go)
- experience and level-ups

## Weights

- product: health 0.7847, attack 1, defence 0.271, quickness 0.5311, graze 0.3564
- sum: health 0.0963, attack 0.66, defence 0.5482, quickness 1.271, graze 7.739

## Wrong winners on fights with a kept-aside body

| gap between scores | product | sum | true_power |
|---|---|---|---|
| under 5% | 30.0 of 100 (10 fights) | 15.0 of 100 (80 fights) | 48.0 of 100 (100 fights) |
| 5 to 20% | 7.6 of 100 (170 fights) | 13.5 of 100 (312 fights) | 2.8 of 100 (178 fights) |
| over 20% | 0.0 of 100 (690 fights) | 0.0 of 100 (478 fights) | 0.0 of 100 (592 fights) |
| all | 1.8 of 100 (870 fights) | 6.2 of 100 (870 fights) | 6.1 of 100 (870 fights) |

## The goal set before (product)

- Gap over 20%: 0.0 wrong in 100, goal at most 10: met.
- Gap under 5%: the higher score wins 70.0 in 100, goal 40 to 60: MISSED.

## Ten worst misses of the product

- goblin-1+graze beat goblin-1+quickness 2 times with 14% less score: {"name": "goblin-1+graze", "health": 40, "attack": 10.0, "defence": 2.0, "quickness": 10.0, "graze": 0.2, "reach": 1, "stamina": 100.0, "true_power": 15.0} against {"name": "goblin-1+quickness", "health": 40, "attack": 10.0, "defence": 2.0, "quickness": 15.0, "graze": 0.05, "reach": 1, "stamina": 100.0, "true_power": 15.0}
- troll-5+graze beat troll-5+quickness 1 times with 14% less score: {"name": "troll-5+graze", "health": 290, "attack": 41.5, "defence": 11.9, "quickness": 10.0, "graze": 0.2, "reach": 1, "stamina": 140.0, "true_power": 76.45} against {"name": "troll-5+quickness", "health": 290, "attack": 41.5, "defence": 11.9, "quickness": 15.0, "graze": 0.05, "reach": 1, "stamina": 140.0, "true_power": 76.45}
- wolf-5 beat orc-1 5 times with 10% less score: {"name": "wolf-5", "health": 77, "attack": 25.0, "defence": 7.2, "quickness": 10.0, "graze": 0.05, "reach": 1, "stamina": 140.0, "true_power": 36.300000000000004} against {"name": "orc-1", "health": 150, "attack": 18.0, "defence": 5.0, "quickness": 10.0, "graze": 0.05, "reach": 1, "stamina": 100.0, "true_power": 35.5}
- goblin-1+quickness beat goblin-1+health 1 times with 10% less score: {"name": "goblin-1+quickness", "health": 40, "attack": 10.0, "defence": 2.0, "quickness": 15.0, "graze": 0.05, "reach": 1, "stamina": 100.0, "true_power": 15.0} against {"name": "goblin-1+health", "health": 60, "attack": 10.0, "defence": 2.0, "quickness": 10.0, "graze": 0.05, "reach": 1, "stamina": 100.0, "true_power": 17.0}
- orc-5+health beat orc-5+attack 4 times with 8% less score: {"name": "orc-5+health", "health": 258, "attack": 33.5, "defence": 7.7, "quickness": 10.0, "graze": 0.05, "reach": 1, "stamina": 140.0, "true_power": 63.150000000000006} against {"name": "orc-5+attack", "health": 172, "attack": 50.25, "defence": 7.7, "quickness": 10.0, "graze": 0.05, "reach": 1, "stamina": 140.0, "true_power": 71.3}
- troll-5+graze beat troll-5+defence 3 times with 4% less score: {"name": "troll-5+graze", "health": 290, "attack": 41.5, "defence": 11.9, "quickness": 10.0, "graze": 0.2, "reach": 1, "stamina": 140.0, "true_power": 76.45} against {"name": "troll-5+defence", "health": 290, "attack": 41.5, "defence": 17.85, "quickness": 10.0, "graze": 0.05, "reach": 1, "stamina": 140.0, "true_power": 79.425}

## Circles (A beats B beats C beats A): 0


## Bodies, by the product score

| rank | body | score | health | attack | defence | quickness | graze | reach | stamina | true_power |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | troll-10 | 4.147e+04 | 329 | 58 | 17 | 10 | 0.05 | 1 | 190 | 99.4 |
| 2 | troll-5+attack | 3.684e+04 | 290 | 62.25 | 11.9 | 10 | 0.05 | 1 | 140 | 97.2 |
| 3 | troll-5+health | 3.376e+04 | 435 | 41.5 | 11.9 | 10 | 0.05 | 1 | 140 | 90.95 |
| 4 | troll-5+quickness | 3.046e+04 | 290 | 41.5 | 11.9 | 15 | 0.05 | 1 | 140 | 76.45 |
| 5 | troll-5+defence | 2.722e+04 | 290 | 41.5 | 17.85 | 10 | 0.05 | 1 | 140 | 79.42 |
| 6 | troll-5+graze | 2.611e+04 | 290 | 41.5 | 11.9 | 10 | 0.2 | 1 | 140 | 76.45 |
| 7 | troll-5 | 2.456e+04 | 290 | 41.5 | 11.9 | 10 | 0.05 | 1 | 140 | 76.45 |
| 8 | orc-10 | 2.3e+04 | 201 | 52.5 | 11.3 | 10 | 0.05 | 1 | 190 | 78.25 |
| 9 | orc-5+attack | 1.774e+04 | 172 | 50.25 | 7.7 | 10 | 0.05 | 1 | 140 | 71.3 |
| 10 | orc-5+health | 1.626e+04 | 258 | 33.5 | 7.7 | 10 | 0.05 | 1 | 140 | 63.15 |
| 11 | orc-5+quickness | 1.467e+04 | 172 | 33.5 | 7.7 | 15 | 0.05 | 1 | 140 | 54.55 |
| 12 | troll-1 | 1.38e+04 | 260 | 28 | 8 | 10 | 0.05 | 1 | 100 | 58 |
| 13 | human-10 | 1.366e+04 | 153 | 44 | 6.6 | 10 | 0.05 | 1 | 190 | 62.6 |
| 14 | orc-5+defence | 1.306e+04 | 172 | 33.5 | 11.55 | 10 | 0.05 | 1 | 140 | 56.47 |
| 15 | orc-5+graze | 1.257e+04 | 172 | 33.5 | 7.7 | 10 | 0.2 | 1 | 140 | 54.55 |
| 16 | wolf-10 | 1.224e+04 | 120 | 40.5 | 12.9 | 10 | 0.05 | 1 | 190 | 58.95 |
| 17 | orc-5 | 1.183e+04 | 172 | 33.5 | 7.7 | 10 | 0.05 | 1 | 140 | 54.55 |
| 18 | goblin-10 | 9981 | 95 | 43.5 | 8.9 | 10 | 0.05 | 1 | 190 | 57.45 |
| 19 | human-5 | 5531 | 124 | 25 | 3 | 10 | 0.05 | 1 | 140 | 38.9 |
| 20 | orc-1 | 5160 | 150 | 18 | 5 | 10 | 0.05 | 1 | 100 | 35.5 |
| 21 | wolf-5 | 4623 | 77 | 25 | 7.2 | 10 | 0.05 | 1 | 140 | 36.3 |
| 22 | goblin-5 | 3674 | 64 | 25 | 5 | 10 | 0.05 | 1 | 140 | 33.9 |
| 23 | human-1 | 1284 | 100 | 10 | 0 | 10 | 0.05 | 1 | 100 | 20 |
| 24 | goblin-1+attack | 1263 | 40 | 15 | 2 | 10 | 0.05 | 1 | 100 | 20 |
| 25 | wolf-1 | 1198 | 45 | 12 | 3 | 10 | 0.05 | 1 | 100 | 18 |
| 26 | goblin-1+health | 1158 | 60 | 10 | 2 | 10 | 0.05 | 1 | 100 | 17 |
| 27 | goblin-1+quickness | 1045 | 40 | 10 | 2 | 15 | 0.05 | 1 | 100 | 15 |
| 28 | goblin-1+defence | 910.5 | 40 | 10 | 3 | 10 | 0.05 | 1 | 100 | 15.5 |
| 29 | goblin-1+graze | 895.4 | 40 | 10 | 2 | 10 | 0.2 | 1 | 100 | 15 |
| 30 | goblin-1 | 842.2 | 40 | 10 | 2 | 10 | 0.05 | 1 | 100 | 15 |

