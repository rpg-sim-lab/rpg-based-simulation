---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK
phase: inprogress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK

## Title
The HUD tells what happened and leads back

## Status
IN_PROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src 0; layers 1

## Request Summary
The news, the opened event, links between things, back and go to.

## Scope
1. News with three weights from the list of events: big, normal, small. A fight that ends in a death is that death's row; many blows are one fight.
2. The opened event: who, what, whom, when, and up to three events of the last day that led to it. Opening it pauses and moves the map and the clock; opening anything else never moves the map.
3. Every name is a link; back restores the thing and its time; pages of one thing are no step.
4. Previous and next event: of the creature last opened when it has one, else of the world.
5. Nothing gives away what was not watched yet: no marks ahead on the time bar; going back keeps later news visible but dimmed.
6. Mouse-over, built as `on focus`: the word, the exact number, the full sentence.

## Out of Scope
World view, filters of the news that reach the map, messages that interrupt.

## Acceptance Criteria
- Proof 3 of section 6 is a test.
- No panel or form holds the name of a fact, event or kind, a colour or a size; a check finds none (section 5, F4 to F6).
- On a nightly record: each death of the record is one row, with its killer where the record names one; no blow is a row of its own.
- From a killer to the victim and back gives the same thing, page and tick.
- Fights, causes and weights are named values of the core with tests of their own.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS (before this one)
- TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK (shares the fight and death marks and `go to`)

## Related Docs
- docs/viewer/hud_design.md (section numbers below are its)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK/

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Which kinds count as normal is a row in a list, because other worlds have other kinds.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
Thousands of rows in a record; a watcher wants the about 130 that matter.

## Approach
The fight rule of the web page (quiet ticks that end a fight) is taken over, with its tests.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
