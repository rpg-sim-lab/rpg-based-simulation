---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-PLAN-TAKES-IN-THE-APPROVED-HUD-DESIGN
phase: done
date: 2027-01-02
tags: [architecture, rendering, hud]
---

# TCK-20270102-THE-VIEWER-PLAN-TAKES-IN-THE-APPROVED-HUD-DESIGN

## Title
The viewer plan takes in the approved HUD design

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
files 18; src 0; layers 1

## Request Summary
The HUD's first version is approved, on the condition that it can be extended and changed later without a rebuild (rpg-private#2 8303506388). Its pages go into the repository, and map and HUD get one plan on one core.

## Scope
1. `docs/viewer/hud_design.md`, `hud_picture_list.md`, the longer `hud_references.md`, as written by hud-designer; later text of the map page by viewer-designer.
2. The wiring plan: the core owns the list of opened things; a panel is given its thing and its source; each value has a status; the build tickets of both sides in one order.
3. Four HUD tickets, the changed core and map tickets, one epic for both.

## Out of Scope
Viewer code, art, the record fields (RPG side).

## Acceptance Criteria
- Every fixed rule (F1 to F6) and each of the ten proofs of the HUD design stands in a ticket as an acceptance criterion or in its scope.
- Lines that the owner has not seen stay marked as proposals.
- The doc tests pass.

## Related Tickets
- TCK-20270102-THE-VIEWER-PLAN-FOLLOWS-THE-APPROVED-LIVE-MAP-DESIGN
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT and its nine children
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION, TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA (RPG side)

## Related Docs
- docs/viewer/hud_design.md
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
The plan let the map own one selected body. With that the HUD could not open an event or a people, nor ever show two things beside each other, without a rebuild.

## Approach
What is expensive to change later (who owns the opened things, how a panel gets its data, lists, places, theme) goes into the first tickets; everything else costs rows in lists.

## Revert Path
Revert the commit; text only.

## Implementation Notes
The folder and the epic of the live map now hold both sides and were renamed for it.

## Test Summary
- `pytest tests/docs tests/tools/test_session_viewer_domain.py tests/tools/test_layer_registry.py tests/tools/test_validate_frontmatter.py -m "not slow"`: 222 passed, 2 skipped, 1 expected failure. Text only, no new test.

## Files Changed
five pages in docs/viewer/, eleven files in todos/the-viewer-in-godot/

## Completion Summary
Map and HUD have approved designs, one plan and nine build tickets in one order. Building waits for the owner's word.
