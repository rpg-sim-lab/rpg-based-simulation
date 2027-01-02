---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-SHOWS-EVERYTHING-KNOWN-ABOUT-A-CREATURE
phase: open
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-SHOWS-EVERYTHING-KNOWN-ABOUT-A-CREATURE

## Title
The HUD shows everything known about a creature

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 0; layers 1

## Request Summary
The detail pages Fighting, Things and Life, and the facts that the record gets from the RPG side.

## Scope
1. Life: last day as a strip, latest events, hours lived, family last. Needs no new field.
2. Running action, readiness, hunger, tiredness in the first view.
3. Fighting and Things: stats, skills, attributes, worn gear, carried items, wounds, stamina.
4. The last forms: strip, slots with numbers.
5. One page open at a time; the choice stays for the next creature.

## Out of Scope
Why a goal was chosen, talent, beliefs.

## Acceptance Criteria
- Proof 6, second half, is a test: an unknown item gets the stand-in and its plain name.
- No panel or form holds the name of a fact, event or kind, a colour or a size; a check finds none (section 5, F4 to F6).
- Points 2 and 3 change lists only, apart from the new forms; if a panel's code must change, the cut is wrong and is repaired first.
- An older record shows `not recorded` on a detail page and leaves the fact out of the first view.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS (before this one)
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (rpg side: points 2)
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA (rpg side: point 3)

## Related Docs
- docs/viewer/hud_design.md (section numbers below are its)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
none yet

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
- Points 2 and 3 are BLOCKED until the record holds the fields; point 1 is not. Each group of facts can come as a commit of its own when its fields are there.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
A watcher who wants to know why a creature won finds no answer.

## Approach
The real test of the lists: new facts cost rows, no code.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
