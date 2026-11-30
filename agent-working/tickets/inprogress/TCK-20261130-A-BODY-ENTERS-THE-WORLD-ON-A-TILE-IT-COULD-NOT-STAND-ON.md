---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON
phase: open
date: 2026-11-30
tags: [lifecycle]
---

# TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON

## Title
A body that enters the world mid-run can be placed outside the world, or on a wall, a blocked tile or a building, because the spawn search tests occupancy only

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30. HARD, to reproduce (rpg-designer, drafts/rpg-designer-k4-k5-final-read-addendum.md 4189fe35, Q2). Law: LAW-POSITION-IN-WORLD.

Found by: gate run 46272734349 on main 937a8af59 (#715 7269352202, executed by the ubuntu lead). V5 on frontier_living_world s44: 8475 violations, bodies e56 and e57 at about (69,8), outside the world from t754. Absent in the two runs on a6500f95e. That is a different fork of the world, not a fix: the mechanism is in the code on main.

Mechanism (INSPECTED on a6500f95e; generator, risen and births files unchanged on origin/main):
- `EntityGenerator.free_spawn_position` (src/systems/world_systems/generator.py:106) tests only occupancy (tiles near live bodies, tiles claimed this tick). It never asks `is_inside_world`, walls, blocked tiles or buildings. Callers: births (src/world/births.py:204), risings (src/engine/risen.py:62), and the two generator spawns (generator.py:174, 234).
- The mother blocks the whole first ring, so the search starts at ring 2, and its first offset is (-2,-2). frontier_living_world's extent starts at y = 10, so a mother at (71,10) gives a birth at (69,8), the reported tile. That the row itself was a birth is INFERENCE.
- It's permanent: a step needs its target tile inside the world, so such a body can never step back.

Why it's HARD though absent on a6500f95e: it's a mechanism on bodies an M1 item (#1019 births) adds, not a row.

Overlap scan: search_docs (free_spawn_position, births placed outside the world, spawn ring), graphify and the todos. Nearest: done TCK-20261003-GLOBAL-RAID-SPAWNS-AT-HARDCODED-ORIGIN-OUTSIDE-EVERY-REGION (a caller's origin), done TCK-20260716-PLACELEGAL-HARDLAW (compile-time placement only), done TCK-20261005-LAW-OCCUPANCY-COLLISION-HARD-LAW-ERRORS-ON-MAIN (DEV-015, the occupancy test), done TCK-20261009-PURSUING-GUARDS-RUN-HUNDREDS-OF-TILES-OFF-THE-MAP-AND-STARVE (the step check). None covers the tile test.

## Scope
1. **Repro first, executed as a unit test** (seconds, no long run): a state with declared regions and a living mother on the edge row; `free_spawn_position` returns a tile with `static_obstruction(tile, state)` not None. Twins: a building tile, a blocked tile, a wall. A control inside the world returns today's tile unchanged.
2. Fix: a candidate tile must also have `static_obstruction(tile, state) is None` (the public name lodging.py:305 already uses). The search order, radius 5 and offset (0,0) stay. If the layering test refuses systems -> engine, use an existing allowed route and say which; don't add a pin silently.
3. `NoFreeSpawnTileError`: births and risings catch it (NEWBORN_UNPLACED; a skipped rising). The two generator spawns (174, 234) don't: show by test that their callers can't now crash a tick, or handle it the same typed way. Include a lodged mother's own position (a building tile).
4. Docs: one sentence of law, "A body enters the world only on a tile it could stand on: inside the world, and not a wall, a blocked tile or a building." (ch06, or the ch04 scheduling neighbour); a divergence entry; a parity row.

## Out of Scope
- The step check (done TCK-20261009), compile-time placement, and who spawns what.
- Moving bodies already outside.

## Acceptance Criteria
- The repro fails on main and passes after the fix; the twins and the control pass; a kernel birth on an edge row ends inside, with V5 = 0 in it; a mutant (drop the test) fails.
- Expected: hashes move only in worlds with a mid-run add beside an edge, wall or building. A moved hash in a world with no mid-run add is a STOP. A repin is an owner ask.
- tests/unit, integration, architecture, mechanic_scenarios and the checkpoint/digest tests by name are green.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (#1019), the tickets in the overlap scan
- TCK-20261103-TWO-UNOWNED-V3-STARVATIONS-APPEARED-ON-MAIN-WITH-THE-RETREAT-FIX (same gate reading)

## Related Docs
- docs/mechanics/06_worldbuilding_foundation.md (topology), docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md (DEV-015)

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-k4-k5-final-read-addendum.md (4189fe35)

## Related Code Areas
- src/systems/world_systems/generator.py, src/world/births.py, src/engine/risen.py, src/core/spawn_errors.py, src/core/region_resolution.py (is_inside_world)

## Assumptions / Open Questions
- Order: after the newborn first-decision fix, one item per branch (the designer's order; its M1 place is the owner's).

## Durable state, lifecycle and clocks
- No new state. The test reads the existing state, at spawn time only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
