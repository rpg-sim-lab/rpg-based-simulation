---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-NEW-SEATS-GET-THE-COMPACTION-WINDOW
phase: done
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# TCK-20270102-NEW-SEATS-GET-THE-COMPACTION-WINDOW

## Title
Newly opened seats run with the compaction window from the start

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
files 7; src 0; layers 1

## Request Summary
The owner wants the compaction window and the current working rules for all new seats (rpg-private#2 8301552095).

## Scope
1. `viewer-planner`, `viewer-designer`, `hud-designer` and `asset-planner` join `COMPACTION_PILOT_SEATS`.
2. The owner-rule row and the two guide texts say that every newly opened seat joins together with its role.

## Out of Scope
The size of the window; seats that are closed.

## Acceptance Criteria
- The launcher passes the window to the four seats and to no other new one.
- At 225k each of them is told to bring its note up to date.

## Related Tickets
- TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-HUD-DESIGNER-SEAT

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- agent-working/lead/rules_in_force.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
tools/sessions/context_size.py, tools/sessions/launch.py

## Assumptions / Open Questions
The list stays explicit: a seat enters it in the change that adds its role.

## Durable state, lifecycle and clocks
none

## Problem
Each new seat needed an owner ask of its own before it got the window; without it the seat has to be reset by hand.

## Approach
Name the four new seats in the one list the launcher and the hooks read, and change the rule so that the next seat needs no ask.

## Revert Path
Revert the commit; the seats then reset at 250k again.

## Implementation Notes
A running seat gets the window only when it is launched again.

## Test Summary
- Launch, context, start-hook and seat-note suites and the roster suites: 291 passed.

## Files Changed
tools/sessions/context_size.py, two test files, docs/guides/agent_session_reset_boundaries.md, docs/agent-monitoring/schema.md, agent-working/lead/rules_in_force.md

## Completion Summary
The four new seats have the compaction window, and every later seat gets it with its role.
