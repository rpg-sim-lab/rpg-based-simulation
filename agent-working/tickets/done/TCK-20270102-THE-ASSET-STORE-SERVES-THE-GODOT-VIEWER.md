---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-ASSET-STORE-SERVES-THE-GODOT-VIEWER
phase: done
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-ASSET-STORE-SERVES-THE-GODOT-VIEWER

## Title
The asset store serves the Godot viewer as a second client

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
The plan of the Godot viewer is on main. The decisions of the asset store were made for one web client; the owner approved one record for the second client (rpg-private#2 8304159871).

## Scope
1. Decision D26 in the asset store's ADR.
2. The store contract: the name rule for every family, and what was decided about aliases.
3. The four tickets of asset batch 1.

## Out of Scope
Code, art, a release; the export of several frames; the future of the web map.

## Acceptance Criteria
- D26 says what the owner approved and names the decisions it extends.
- The contract says what is decided and what is not built yet.
- The asset and doc tests pass.

## Related Tickets
- TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES, TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS, TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE, TCK-20270102-FIGHTS-DEATHS-AND-ACTIONS-GET-A-PICTURE (filed here)
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20261012-VISUAL-ASSETS-V2-TERRAIN-ALIASES (the earlier answer)
- TCK-20261011-VISUAL-ASSETS-BUILD-EXPORTS-FRAME-ONE-ONLY

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/assets/store_contract.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
none

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
N/A: text and tickets only

## Problem
The record of decisions named a second client as a reason to look again, and kept aliases out of every export.

## Approach
One new decision that extends the older ones, instead of seven changed rows; the contract points to it.

## Revert Path
Revert the commit; text only.

## Implementation Notes
Older rows are left as they were written; the status line names the ones that D26 extends.

## Test Summary
- `pytest tests/docs -m "not slow"`: 91 passed, 2 skipped, 1 expected failure.
- The tests under `tests/visual_assets` that read the contract, the ADR or a ticket folder (8 files): 138 passed.
- Not run: the rest of the asset tests; no asset code changed.

## Files Changed
docs/architecture/visual_asset_foundation_adr.md, docs/assets/store_contract.md, five files in todos/the-viewer-gets-its-pictures/, this ticket

## Completion Summary
The decision is recorded and the four tickets are filed. Nothing is built; two tickets wait for the owner's yes to build them, two for his order of real art.
