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
- Wolf runs (hunger 85, 60 and 0; goblin, small plant eater, person): same attack ticks, hits and deaths on both trees; no attack on a person on either. Next to a goblin a hungry wolf still picks the fight goal; whether a fight was already on or the goblin was coming was not separated.
- Side finding: the wolf-and-person test staged the person in a region whose terrain drains 20 health a tick, so the person died of that. Staging fixed here.
