---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES
phase: open
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES

## Title
The export carries names and aliases

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 6; src 0; layers 1

## Request Summary
The Godot viewer finds a picture by the recorded name. Some names reach their picture only through an alias, and aliases and English names never leave the registry today.

## Scope
1. `export-runtime --names` also writes `names.json`: for every registry key its aliases, its English name when it has one, its safety class and its fallback.
2. A typed record for the file, with a size bound in the budgets page.
3. The name rule of the store contract is cited in the file's description; the known gap about aliases is closed.

## Out of Scope
A new release; new keys, names or aliases (23 terrains have no English name: they come with the first figures); the web client.

## Acceptance Criteria
- Without the switch every file of the export is byte-identical to today.
- With the switch, release rc-0012 exports, and `plain`, `ruin`, `river`, `shop`, `camp`, `dungeon` and `lair` lead to their pictures by the written rule.
- An alias whose target has no picture in the release is listed with its fallback, not dropped.
- The strict local Aseprite proof is run again, because the change touches the guarded store files.

## Related Tickets
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (reads the result)
- TCK-20270102-THE-ASSET-STORE-SERVES-THE-GODOT-VIEWER

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/assets/store_contract.md
- docs/assets/budgets.md

## Related Stored Artifacts
none yet

## Related Code Areas
visual_assets/store/runtime_export.py, visual_assets/store/cli.py, visual_assets/store/contracts/; to follow: the switches `--animation` and `--slices`

## Assumptions / Open Questions
Building is open for the viewer's core and map (rpg-private#2 8303924550); whether that covers this ticket is asked by asset-planner.
Parked: waits on decision rpg-private#2 8303924550 since 2027-01-02

## Durable state, lifecycle and clocks
one generated file per export, written once with the export, never changed; no clock

## Problem
A world full of `plain` would show stand-ins, or the viewer would need its own list of names.

## Approach
One more optional file beside `animation.json` and `slices.json`, from the registry that the release is already checked against.

## Revert Path
Revert the commit; nothing depends on the file before the viewer reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
