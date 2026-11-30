---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON
artifact_type: investigation
tags: []
---

# Investigation: why a body could enter the world on a tile it could not stand on

Written at close (2026-11-30, rpg-implementer-3); the mechanism was read before the code and is dated as such in plan.md.

- Cause (inspected, then executed): `EntityGenerator.free_spawn_position` tested occupancy only. Executed on main 6cfa69591: a mother at (71, 10) in a world whose extent starts at y = 10 gets (69.0, 8.0), reason OUT_OF_BOUNDS (the red run, spawn_tile/red.out). Interior control (70, 60) gets (68, 58): ring 2's first offset, as read from `_SPAWN_OFFSETS`.
- Callers found beyond the ticket's list: `spawn_monster` is also called from boss.py (two sites), calamity.py and creature_territory.py, none catching `NoFreeSpawnTileError`; the designer ruled each answer (6cad6b52).
- Guards found by the first S10: K6c (species argument) and the spawn-site ratchet key on the literal call `generator.spawn_monster` and its enclosing function; a shared helper or a moved spawn hides the site. Both guards pass unchanged on the final head.
- Layering: contract phase18 bans systems -> engine, so the standable-tile test moved to src/core.
- Id consumption: a raising `spawn_monster` still consumes an id on its generator instance (inspected); no hash moved.
