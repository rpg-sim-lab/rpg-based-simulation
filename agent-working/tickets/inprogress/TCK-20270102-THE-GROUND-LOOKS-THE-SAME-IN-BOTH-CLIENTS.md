---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS

## Title
The ground looks the same in both clients

## Status
INPROGRESS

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
The web map picks ground variants and draws borders by rules that exist only in its own code. The viewer must draw the same ground. Owner's rule (rpg-private#2 8304526259): both clients show the same ground for the same world; it differs only when the world itself is different.

## Scope
1. One data file, by terrain NAME: the order of the terrains at borders, the built terrains with hard edges, the border depth, the seed, and the pick number of each terrain. The web code picks a border piece by the terrain's old number (`border:<mask>:<number>:<turn>`), so a client that knows only names needs that number to pick the same piece.
2. One file of test values: picks of a variant for given key and cell, and the border pieces of small maps (corners, built terrains, map edge, unknown terrain).
3. The web code passes the values and its own table is checked against the data file.

## Out of Scope
The viewer's side (its map ticket); any change of the order or the look; per-pair border art.

## Acceptance Criteria
- Two worlds with the same terrain names in the same cells give the same picks; the seed is one constant and no client or world setting changes it.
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
agent-working/stored_artifacts/TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS/

## Related Code Areas
frontend/src/visualAssets/pickDetail.ts, frontend/src/visualAssets/terrainBorders.ts, tests/visual_assets/

## Assumptions / Open Questions
The owner opened the build of this ticket (rpg-private#2 8304576590). Where an alias such as `plain` is used, the hash takes the KEY of the target, not the recorded name; the values must show this.

## Durable state, lifecycle and clocks
N/A: constants and test data, nothing is written at run time

## Problem
The web code knows terrains by old numbers; a run record holds names. Two clients with two tables would show two different worlds.

## Approach
The rule and its values become data that both clients are tested with.

## Revert Path
Revert the commit; the web code keeps its own table throughout.

## Implementation Notes
The rules are data in `visual_assets/ground/ground_rules.json` (by terrain name, with the pick number that border pieces need). `tests/visual_assets/ground_reference.py` is a second implementation written from the rules page; it computed `ground_test_values.json`. The web code is unchanged and is tested against both files. The worker wrote everything but found the shared test lock busy; asset-planner generated the values, ran the tests and committed.

## Test Summary
- Python: `test_ground_rules.py`, `test_boundaries.py`, `test_terrain_aliases.py`, `test_no_ignored_files.py`, `tests/docs`: 252 passed, 2 skipped, 1 xfailed.
- Web: the new test 16 passed (two maps added after the review); all visual-asset web tests without a browser environment: 251 passed, 42 page tests cannot run on this host's Node and run in CI.
- Controls in a changed copy of the rules file: seed 2 (1 web test fails), another number for forest (11), two terrains' numbers swapped (2).

## Files Changed
visual_assets/ground/ground_rules.json, visual_assets/ground/ground_test_values.json, tests/visual_assets/ground_reference.py, tests/visual_assets/test_ground_rules.py, frontend/src/visualAssets/__tests__/groundRules.test.ts, docs/assets/store_contract.md

## Completion Summary
The ground rules stand once, by terrain name, with test values that any client can be checked against. The web map draws as before.
