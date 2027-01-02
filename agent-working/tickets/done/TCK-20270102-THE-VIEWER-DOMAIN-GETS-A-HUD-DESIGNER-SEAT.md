---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-HUD-DESIGNER-SEAT
phase: done
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-HUD-DESIGNER-SEAT

## Title
The viewer domain gets a designer seat for the HUD

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
The owner splits the design of the viewer: the live map stays with `viewer-designer`, the HUD gets a seat of its own (rpg-private#2 8300644215, 8301476395).

## Scope
1. Role `hud-designer` in `registries/session_roles.yaml` with its card; `viewer-planner` accepts work from both designers.
2. `docs/plans/hud_delivery_roadmap.md` belongs to the viewer domain.

## Out of Scope
An implementer role and worker rights; any viewer code.

## Acceptance Criteria
- The role card exists and fits the card budget; the cards of both designers say whose part is whose.
- The session validator and its tests pass.

## Related Tickets
- TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-PLANNER-SEAT

## Related Docs
- docs/viewer/viewer_wiring_plan.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
registries/session_roles.yaml, tools/sessions/cards/

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
Map and HUD are two design fields; one designer seat for both would hold up one of them.

## Approach
A second designer role in the same domain with one shared planner, so that both designs end in one plan and one core.

## Revert Path
Revert the commit; nothing reads the new entries but the session tools.

## Implementation Notes
Same form as the other viewer seats.

## Test Summary
- `python -m tools.sessions.validate`: 0 findings, 35 roles.
- Session suites touched by a new role: 171 passed.

## Files Changed
registries/session_roles.yaml, tools/sessions/cards/ (three cards), four test files

## Completion Summary
The HUD has its own designer seat; the live map stays with `viewer-designer`, the final plan with `viewer-planner`.
