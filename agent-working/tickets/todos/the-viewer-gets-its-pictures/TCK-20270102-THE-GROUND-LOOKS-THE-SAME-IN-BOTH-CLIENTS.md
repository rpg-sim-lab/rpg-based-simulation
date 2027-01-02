---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS
phase: open
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS

## Title
The ground looks the same in both clients

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R2

## Estimate
files 7; src 0; layers 1

## Request Summary
The web map picks ground variants and draws borders by rules that exist only in its own code. The viewer must draw the same ground.

## Scope
1. One data file, by terrain NAME: the order of the terrains at borders, the built terrains with hard edges, the border depth, the seed.
2. One file of test values: picks of a variant for given key and cell, and the border pieces of small maps (corners, built terrains, map edge, unknown terrain).
3. The web code passes the values and its own table is checked against the data file.

## Out of Scope
The viewer's side (its map ticket); any change of the order or the look; per-pair border art.

## Acceptance Criteria
- The web map draws exactly as before; its existing pick and border tests stay unchanged and pass.
- A test fails when the web table and the data file differ.
- Every terrain of the registry is either in the order or in the list of built terrains.
- The test values are computed once without the web code, so that they can show a fault in it.

## Related Tickets
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (reads the result)
- TCK-20270102-THE-ASSET-STORE-SERVES-THE-GODOT-VIEWER

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/assets/pilot_terrain_m5_criteria.md (the order, AM5-B)

## Related Stored Artifacts
none yet

## Related Code Areas
frontend/src/visualAssets/pickDetail.ts, frontend/src/visualAssets/terrainBorders.ts, tests/visual_assets/

## Assumptions / Open Questions
Building is open for the viewer's core and map (rpg-private#2 8303924550); whether that covers this ticket is asked by asset-planner. Where an alias such as `plain` is used, the hash takes the KEY of the target, not the recorded name; the values must show this.
Parked: waits on decision rpg-private#2 8303924550 since 2027-01-02

## Durable state, lifecycle and clocks
N/A: constants and test data, nothing is written at run time

## Problem
The web code knows terrains by old numbers; a run record holds names. Two clients with two tables would show two different worlds.

## Approach
The rule and its values become data that both clients are tested with.

## Revert Path
Revert the commit; the web code keeps its own table throughout.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
