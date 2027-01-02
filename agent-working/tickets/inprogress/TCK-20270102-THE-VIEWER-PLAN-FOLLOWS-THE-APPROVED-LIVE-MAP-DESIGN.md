---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-PLAN-FOLLOWS-THE-APPROVED-LIVE-MAP-DESIGN
phase: open
date: 2027-01-02
tags: [architecture, rendering, hud]
---

# TCK-20270102-THE-VIEWER-PLAN-FOLLOWS-THE-APPROVED-LIVE-MAP-DESIGN

## Title
The viewer plan follows the approved live map design

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
The live map design for the first version is approved (rpg-private#2 8301668278). It gets its page in the repository, and the wiring plan is corrected where it says something else.

## Scope
1. `docs/viewer/live_map_design.md`, as written by viewer-designer.
2. The wiring plan: shared selection and filters, no moving camera in the first version, nine species instead of six, figure size 16x24, who designs the map and who the HUD, the ticket for the added record fields.
3. `docs/viewer/hud_references.md`: a reading list for the HUD, as written by hud-designer (rpg-private#2 8301706709).

## Out of Scope
The HUD design, the build tickets and the picture list (after the HUD design); viewer code; art.

## Acceptance Criteria
- The wiring plan contradicts no line of the map design.
- Lines that the owner has not seen stay marked as proposals.
- The doc tests pass.

## Related Tickets
- TCK-20270102-THE-OLDER-RENDER-PLANS-SAY-THAT-GODOT-SHOWS-THE-GAME
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (owned by rpg-planner)
- TCK-20261011-VISUAL-ASSETS-BUILD-EXPORTS-FRAME-ONE-ONLY

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
none

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
The wiring plan was written before the design: it let the map own the selection, planned a following camera and counted six species without a figure.

## Approach
The design page says what the watcher sees; the wiring plan points to it and keeps only structure and order of work.

## Revert Path
Revert the commit; text only.

## Implementation Notes

## Test Summary

## Files Changed
docs/viewer/live_map_design.md, docs/viewer/hud_references.md, docs/viewer/viewer_wiring_plan.md

## Completion Summary
