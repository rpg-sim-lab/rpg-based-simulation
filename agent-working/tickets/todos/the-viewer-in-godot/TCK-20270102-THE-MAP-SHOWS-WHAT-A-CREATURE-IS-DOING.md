---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-SHOWS-WHAT-A-CREATURE-IS-DOING
phase: open
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-MAP-SHOWS-WHAT-A-CREATURE-IS-DOING

## Title
The map shows what a creature is doing: its action, its readiness bar, its health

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
files 8; src 0; layers 1

## Request Summary
The owner wants the readiness bar and the running action on the live map (rpg-private#2 8302590604).

## Scope
1. The running action: one picture above the head with a small bar from its start to its planned end; without an action the job mark stands there.
2. The swing of a blow is such an action: its picture is mirrored to the side of the target, not turned. The hit shows on the tick of the record's `fight` row, not because the bar ends; a swing that is broken off or lands on nobody just disappears. A finished action stays visible for a moment by the core's rule.
3. The readiness bar under the feet, from a blow until the bar is full again; it stands still when the simulation's bar stands still.
4. The health bar above it, only when the body is hurt. The two differ by place and thickness, not by colour alone, and are drawn over all figures.
5. Near step only; the middle step keeps the fight and death marks.
6. A record without these fields shows none of it, and says nothing wrong.

## Out of Scope
Hunger and tiredness (HUD panel), gear, animation, why a goal was chosen.

## Acceptance Criteria
- On a recorded fight, for every blow: the action picture starts and ends on the ticks in the record, the hit mark falls on the tick of the `fight` row, and the readiness bar is empty after the blow and full before the next one.
- An action broken off ends on its tick, not at its planned end.
- An old record (the kept test files) opens and shows no bars of this kind.
- Every value drawn between two rows follows the record's own rule; a test compares it with the written values.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK (before this one)
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (rpg-planner: running action and readiness)

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md
- docs/mechanics/02_combat_laws.md (section 7: readiness and the swing)

## Related Stored Artifacts
none yet

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
- BLOCKED until the record holds the fields. rpg-planner put them all into his ticket: the running action with `what` (row `blow` while swinging; `what` names the attack or the skill), and readiness as a value and its gain per tick, written again whenever the bar leaves that line (another action running, hunger, lost sleep). The viewer draws the line between two rows, up to the full bar, and needs no rule of its own. The gain may come in coarse steps.
- How the bars and the action look is a proposal on the design page; that page decides.
- One 16x16 picture per action kind, shared with the HUD; a plain stand-in until it exists.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
A fight is now two figures side by side and a number that drops; who is about to strike cannot be seen.

## Approach
Draw only what the record says: start, planned end and target of the action, value and gain of the bar.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
