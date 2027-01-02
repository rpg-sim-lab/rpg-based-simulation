---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS
phase: inprogress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS

## Title
The HUD shows one creature, built from lists

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 16; src 0; layers 1

## Request Summary
The frame of the HUD and its first opened thing. The owner's condition: it can be extended and changed later without a rebuild (rpg-private#2 8303506388).

## Scope
1. The six lists as data files: kinds of things, pages, facts, events, places, words. An error in a list is told by name when the program starts.
2. The first forms: text, number, bar, a name to open, rows of names (the line over time moved to the world view ticket, which needs it first; a word stands for a picture); each a small scene of its own.
3. The places on the screen for a wide and a narrow window; one key hides all; the HUD tells the map which area is free and takes clicks over its panels first.
4. One theme, named by purpose.
5. The time bar: play, pause, step, speed, jump, now.
6. The opened creature, first view, with what the record has today, in the order of section 3; a dead creature shows how it died. Number alive on top.

## Out of Scope
News, events, world view, detail pages, real pictures (a word stands in), a font with its own licence.

## Acceptance Criteria
- Proofs 1, 2, 4, 6 (first half), 7, 8, 9 and 10 of section 6 are tests, with invented facts and lists.
- No panel or form holds the name of a fact, event or kind, a colour or a size; a check finds none (section 5, F4 to F6).
- A panel is given its thing and its source and fetches nothing itself (F1); each value is drawn with its status (F1a).
- At 1280x720 and on a narrow window no text is cut and no panel covers another; looked at in the virtual screen.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN (before this one)

## Related Docs
- docs/viewer/hud_design.md (section numbers below are its)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS/ (investigation, plan, test_plan)

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Places and theme belong here, because later they are expensive. It needs the core only; the map may be built before or after it. Opened by the owner with the rest of the epic (rpg-private#2 8308283125). Until the map takes clicks, a creature is opened from a page "who is alive".

## Durable state, lifecycle and clocks
none saved.

## Problem
A HUD with its facts and places written into the panels must be touched everywhere for each wish; the approved throwaway page showed it.

## Approach
Lists say what is shown, a few forms say how, the core works out every value.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
