---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS
artifact_type: investigation
date: 2026-12-31
tags: []
---

# Investigation: a power score tried in arena fights

By rpg-planner, 2026-12-31. Design: rpg-designer's plan v1, approved by the owner (#1093 8247841166).

- The scene on quick bodies and grazes already stands two bodies beside each other with walls on their other sides and lets them fight through the real kernel for hundreds of ticks, repeatably per seed. The arena starts from that staging.
- `true_power` is attack + 0.5 x defence + 0.1 x largest health, a plain sum.
- Damage is attack squared / (attack + 2 x defence + 1), so attack and defence do not simply add.
- A body's final stats come from `spawn_combat_stats_are_final` and the derivation from attributes, so bodies "at level 10" need the points of the levels placed first.
- Seeds next to each other share draws; seeds must lie far apart.
- The kernel cannot be told to run fights only. Hunger, sleep, decisions and fleeing stay on unless the staging keeps them out. The first task is to see which of them reach a short fight, and to say so.
