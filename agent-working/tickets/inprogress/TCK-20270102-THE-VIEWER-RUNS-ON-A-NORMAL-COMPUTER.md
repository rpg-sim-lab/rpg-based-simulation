---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER
phase: inprogress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER

## Title
The viewer runs on a normal computer

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src 0; layers 1

## Request Summary
The seats' host has no graphics card and no desktop. The owner watches on his own computer.

## Scope
1. One command builds the program with its art for the system the owner names, and packs it.
2. Opening: a record by file choice or by dropping it on the window, packed (`.gz`) or plain; `run + tick` from the command line, so that a report can point at a moment.
3. One short page: where to get a nightly record and how to open it.

## Out of Scope
Installers, signing, updates, a store, a live connection.

## Acceptance Criteria
- The owner opens a nightly run on his computer and watches it.
- The built program is not in the repository; the command makes it again.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (before this one)

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER/ (investigation, plan, test_plan)

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Opened by the owner, for Windows (rpg-private#2 8307454578). Built on GitHub, not on the seats' host (investigation.md).

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
A viewer that only runs in a virtual screen shows the owner still pictures.

## Approach
Godot's own export; the engine version stays pinned.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
