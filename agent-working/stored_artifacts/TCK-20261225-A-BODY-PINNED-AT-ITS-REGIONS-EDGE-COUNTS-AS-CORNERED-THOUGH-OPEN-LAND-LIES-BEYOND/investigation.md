---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND
artifact_type: investigation
tags: [strategy]
---

# Investigation: pinned at a region's edge

Written at close. By reading, unless marked "trace" (executed runs, read afterwards).

## Cause
`retreat_destination` clamped the away point into the body's region. With the threat on the inner side, the clamped point is no farther from it, so there is no point; the half step is not tried. The home fallback gave none (inferred: no compiler write of `home_region_id` found). No way out means flight chance 0, so the flee bid stays under the floor.

## The two bodies (trace: step 23, scored-brain head a3b7133ed, frontier_living_world)
- goblin-42 at (125,30), wolf at (123,30) when it decided: (125,30) is on goblin_camp's x max. It also lies in haunted_battlefield; the first id in sorted order contained the flight.
- small_plant_eater-44 at (45,10), wolf at (47,10): the corner of trading_hometown. x 41..44 is in no region.
- At distance 2 (distance 1 is the post-tick value) no flight or strike won, and the brain cleared the target. Each body then moved off under another writer.
- On main's src the plant-eater wrote a hold on its own tile and did not move through t68.

## Related reading
- Wander: a body outside every region got no point, so it held.
- Home range: the field exists (`navigation.leash_radius`, `home_position`); `default_leash` returns None for every kind, so no live body has one.
- Two threats on opposite sides: the summed direction can lead past the nearer one (trace, crowded_frontier 42: threats 5 north and 7 south; the nearer raider reaches the body at t13). Frequency not counted.
