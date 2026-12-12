---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261212-TICKETS-DECLARE-ROUTE-AND-ESTIMATE-AND-LIGHT-ROUTES-TAKE-THE-SHORT-PATH
phase: open
date: 2026-12-12
tags: [delivery, process-improvement]
---

# TCK-20261212-TICKETS-DECLARE-ROUTE-AND-ESTIMATE-AND-LIGHT-ROUTES-TAKE-THE-SHORT-PATH

## Title
The ticket format lists Route and Estimate, and R0 and R1 work takes the short path

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Owner answers yes to both questions of the per-stage routes proposal, #1093 7647643520 (2026-12-12). Filed by agent-working-planner-u24. The two texts below are the approved change; verify the comment before editing CLAUDE.md.

## Scope
1. CLAUDE.md, "Ticket Format", "Required sections": after the `## Priority       (P0 | P1 | P2 | P3)` line add
   `## Route          (R0 | R1 | R2 | R3)`
   `## Estimate       (files <n>; src <band>; layers <n>)`
2. CLAUDE.md, after the sentence on `## Problem`, `## Approach` and `## Revert Path`, add:
   "`## Route` and `## Estimate` are required on tickets dated 2026-12-14 or later, epic exempt; the close check reports and never blocks."
3. docs/guides/delivery_process.md, "Delivery routes", add:
   "**Short path (R0, R1).** One dispatch message, no separate plan review and no step reports, one ready message with the head sha, then PR review. The owner merges as before. A blocker or finding is still sent, and a host slot is still asked for before any run. The declared `## Route` picks the path; if the computed route is heavier, the ready message says so. R2 and R3 are unchanged."
4. A test pins the CLAUDE.md date to `ROUTE_FIELDS_REQUIRED_FROM`, as the PR-field date is pinned.

## Out of Scope
- Any other CLAUDE.md line.
- R2 and R3 workflow.
- Blocking on route or on the fields.

## Acceptance Criteria
1. The three texts are in place as written.
2. The date pin test passes and fails if either date changes alone.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY

## Related Docs
- docs/plans/agent_infrastructure/per_stage_delivery_routes.md
- docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
- CLAUDE.md
- tools/ticket_field_values.py (read only)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: docs and a test.

## Problem
The close check expects route fields from 2026-12-14, but the ticket format does not list them, so no ticket declares a route.

## Approach
List the fields in the ticket format and write the owner-approved short path for R0 and R1.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
