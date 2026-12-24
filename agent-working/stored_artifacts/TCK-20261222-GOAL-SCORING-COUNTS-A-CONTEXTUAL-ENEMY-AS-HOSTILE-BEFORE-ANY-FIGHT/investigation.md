---
status: historical
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT
phase: done
date: 2026-12-24
tags: []
---

# Investigation

Base: main c5a1ed39c.
- The scorer passed `combat_engaged=True`; tactics pass `is_engaged`. `is_hostile_compat` counts a contextual row ("threat") in a fight or within 5 tiles, and an "intruder" label only in a fight or when `intruding` is set. Nothing sets `intruding`.
- Catalog sweep at 7 and 5 tiles with and without a fight: 121 pairs unchanged, 22 change; 8 of them (intruder labels) lose the goal within 5 tiles too. Divergence 2.288 lists all 22. rpg-planner accepted the 8 on the condition that a hungry wolf still hunts.
- Staged kernel runs, seed 42, control main: at 7 and 10 tiles both bodies held the fight goal and stood still on main, and take no such goal on the branch. After a blow both choose it on both trees.
- Wolf runs (hunger 85, 60 and 0): a hungry wolf attacks a goblin, a small plant eater and a badly hurt person (5 or 30 of 100 hp) on both trees; a healthy person, or anything when fed, on neither. Goblin, plant eater and the person at 3 tiles: same ticks. The person at 7 tiles: first hit at tick 46 on main, 30 on the branch. The wolf moves the same until tick 23; the person took the fight goal on main and the recover goal on the branch, and walked back toward its resting spot (trace of both bodies). Next to a goblin a hungry wolf still picks the fight goal; whether a fight was already on or the goblin was coming was not separated.
- A first wolf run said "a person on neither". It was wrong: it staged 5 of 5 hp, which is not wounded. The independent review found it.
- Side finding: the wolf-and-person test staged the person in a region whose terrain drains 20 health a tick, so the person died of that, and its strict xfail read an action that a one-hit kill had already cleared. Both fixed; the xfail is removed (rpg-planner-ubuntu decision).

## Trace: a panic flight lapses while the hunter is near
First evidence for TCK-20261223-A-DECIDED-FLIGHT-FROM-A-HOSTILE-HOLDS-WHILE-THE-HOSTILE-HOLDS. Real kernel, compiled `frontier_living_world`, seed 42, hunger 85 wolf, person at 5 of 100 hp, 7 tiles apart, den terrain hazard 0, packages of 2026-12-24 08:40Z. "Main" is c5a1ed39c. Rows show the person when something of it changed; positions are x at y 36.

| tick | main: person | wolf | branch: person | wolf |
|---|---|---|---|---|
| 10 | 95, PANIC_RETREAT to 104, no goal | 90 | same | 90 |
| 12 | 96, PANIC_RETREAT | 91 | same | 91 |
| 13 | 97, PANIC_RETREAT | 91 | same | 91 |
| 15 | 98, PANIC_RETREAT | 93 | same | 93 |
| 16 | 99, PANIC_RETREAT | 93 | same | 93 |
| 18 | 100, PANIC_RETREAT | 94 | same | 94 |
| 19 | 101, PANIC_RETREAT | 94 | same | 94 |
| 20 | 101, PANIC_RETREAT, goal combat_engage (the wolf) | 95 | 101, PANIC_RETREAT, goal recover (rest here) | 95 |
| 21 | 102, PANIC_RETREAT | 96 | 102, PANIC_RETREAT | 96 |
| 22 | 103, PANIC_RETREAT | 96 | 103, PANIC_RETREAT | 96 |
| 23 | 103, flight lapsed, no destination | 97 | 103, flight lapsed, walks to 101 | 97 |
| 24 | (no change) | 98 | 102 | 98 |
| 25 | (no change) | 98 | 101, at its resting spot | 98 |
| 30 | 104, PANIC_RETREAT to 113 again | 102 | hit by the wolf, dead | 100 |

On main the same person is hit and dies at tick 46.
