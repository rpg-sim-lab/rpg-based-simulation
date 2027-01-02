---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-OLDER-RENDER-PLANS-SAY-THAT-GODOT-SHOWS-THE-GAME
phase: done
date: 2027-01-02
tags: [architecture, rendering, hud]
---

# TCK-20270102-THE-OLDER-RENDER-PLANS-SAY-THAT-GODOT-SHOWS-THE-GAME

## Title
The older render and HUD plans say that Godot shows the game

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
files 13; src 0; layers 1

## Request Summary
The viewable game is a Godot program (rpg-private#2 8299664388) with one shared core for a finished run and a live game (rpg-private#2 8300255602). The older plans and the tickets on hold still said that the renderer is undecided, that PixiJS is tried next and that Godot is conditional.

## Scope
1. A direction note and corrected lines in the render and art roadmap, the live map milestone plan, the detailed plan package and plan 01.
2. Plans 05 (browser validation) and 06 (conditional native) become historical.
3. The tickets in `todos/watching-the-world/` say what the decision means for them.
4. The wiring plan: section 6 lists what was corrected and what is left to other owners; design work names viewer-designer.

## Out of Scope
Whether the web map, the two held web tickets and the web panels are dropped (an open question to the owner); the frontend and API contracts (rpg-planner); brainstorm documents; viewer code.

## Acceptance Criteria
- No plan of this domain still calls Godot conditional or PixiJS the next step without the note that this has ended.
- No held ticket is closed or dropped by this change.
- The doc tests pass.

## Related Tickets
- TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-PLANNER-SEAT
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Related Docs
- docs/viewer/viewer_wiring_plan.md
- docs/plans/render_and_art_program_roadmap.md
- docs/plans/live_map_rendering_and_surface_integration_milestone_plan.md
- docs/plans/render-and-art/README.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
none

## Assumptions / Open Questions
Plans 00 to 04 stay active for reading, because their rules for camera, selection, gaps and follow are still used.

## Durable state, lifecycle and clocks
none

## Problem
A seat that read the older plans would have started a browser renderer comparison that is no longer wanted.

## Approach
One note at the top of each plan that is still read, the wrong lines corrected, two plans set to historical; no clean-up of other text.

## Revert Path
Revert the commit; text only.

## Implementation Notes
Plans were corrected where they state the direction. Sections that describe the old gates in detail were left, under the note that they are not continued.

## Test Summary
- `pytest tests/docs tests/tools/test_session_viewer_domain.py -m "not slow"`: 98 passed, 2 skipped, 1 expected failure. Text only, no new test.

## Files Changed
docs/viewer/viewer_wiring_plan.md, two roadmaps in docs/plans/, four files in docs/plans/render-and-art/, five files in todos/watching-the-world/

## Completion Summary
The older render and HUD plans and the held tickets follow the Godot decision. The two web tickets stay on hold until the owner says what becomes of the web map and its panels.
