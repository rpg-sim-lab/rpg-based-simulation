---
status: active
layer: world
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH
date: 2026-12-29
tags: []
---

# Investigation

Read from code and data on main b002a1b0b by a read-only helper; positions from its copy of the compiler's draw, seeds 42 and 43. Nothing was run.

## What a body knows at the start
- Townspeople placed in a settlement region know every building of it (`known_places`, `_person_places`).
- Every other kind with a home range knows the usable food within 10 tiles of its home, and its home is its own first tile, not the camp (`_homed_places`, `home_food_radius_tiles`).
- No row says that a camp knows a place.

## What they can eat
Goblins and orcs eat plants, meat and prepared food, never people or their own side. Without coin that leaves the berry thicket, animal carcasses and prey. Inns ask for coin and a holder that is not hostile.

## The worlds of the daily batch
Nine goblins are scattered over the goblin camp (60 x 35 tiles), five orcs over the orc stronghold (40 x 40).

| world | goblin to the nearest thicket (tiles) | goblins that know one, of 9 (s42 / s43) | orc to the nearest thicket (none is known) |
|---|---|---|---|
| frontier_living_world | 8 to 27 | 0 / 1 | no orcs |
| crowded_frontier | 12 to 33 | 0 / 0 | 79 to 122 |
| frontier_extended | 7 to 27 | 1 / 2 | 84 to 147 |
| frontier_marches | 12 to 32 | 0 / 0 | 17 to 60, in a swamp |
| generated_frontier_3_42 | 12 to 33 | 0 / 0 | 100 to 147 |
| lifecycle_full_coverage_world | 9 to 32 | 0 / 2 | 75 to 132 |
| hero_guild_routing | 9 to 32 | 0 / 2 | no orcs |

So goblins have a thicket near them and mostly do not know it; orcs have none.

## How much a thicket feeds
Ten berries at first, then one every 200 ticks, 12 a day; a berry takes away 30 hunger. An orc needs about 4 a day, a goblin about 8. One thicket keeps about 3 orcs or 1.5 goblins.

## What a data change touches
Resolved worlds are written anew for every world that uses a changed module, the wild food test lists its regions and charges, the test of the starting places names the radius of 10, and later node ids shift.
