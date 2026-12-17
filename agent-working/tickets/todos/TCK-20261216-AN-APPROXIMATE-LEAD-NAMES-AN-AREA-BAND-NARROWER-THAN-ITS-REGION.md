---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261216-AN-APPROXIMATE-LEAD-NAMES-AN-AREA-BAND-NARROWER-THAN-ITS-REGION
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-AN-APPROXIMATE-LEAD-NAMES-AN-AREA-BAND-NARROWER-THAN-ITS-REGION

## Title
An approximate lead names an area band narrower than its region

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filing only (rpg-designer Q1 = A on M1 item 4 S3, relayed by rpg-planner 2026-12-16). Spec item 4 gives APPROXIMATE an area (centre plus radius band). S3 ships a region id only, so APPROXIMATE carries the same information as VAGUE and evidence cannot narrow a lead step by step. The precision label is kept on the lead, so this needs no migration.

## Scope
An area (centre and radius band) on an APPROXIMATE lead, and its use by the walk and the look.

## Out of Scope
PRECISE leads; guild records.

## Acceptance Criteria
- The band centre is never the true x,y: it comes from what the reporter saw, or from a seeded offset inside the band.
- A count "band centre == true position" is 0.

## Related Tickets
TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES

## Related Docs
docs/plans/systemic_world/m1_kernel_spec_items_2_6.md item 4

## Related Stored Artifacts
None.

## Related Code Areas
src/domains/information/lead_location.py, src/engine/lead_search.py

## Assumptions / Open Questions
Non-M1 follow-up unless the planner says otherwise.

## Durable state, lifecycle and clocks
To be decided at pickup.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
