---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT
phase: inprogress
date: 2026-12-25
tags: [testing, documentation]
---

# TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT

## Title
The M1 content-alone probe test and the first draft of the M1 disclosure list

## Status
INPROGRESS

## Tier
standard

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 2; src 0; layers 2

## Request Summary
Asked by rpg-planner on 2026-12-25 (relayed by rpg-planner-ubuntu, dispatched by codebase-planner): one small ticket for writing the probe test of
TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS and the first draft of the M1 disclosure list. Both commits name this ticket and the PR closes it.

## Scope
- Write the probe test in tests/integration/ against the declarations signed off in #1097 comment 8061663029.
- Draft docs/plans/systemic_world/m1_disclosure.md in the format of v1_disclosure.md.

## Out of Scope
Any src/ change. Passing on the record commit (TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS stays open for that). The record itself (TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE stays open).

## Acceptance Criteria
- [ ] The probe test is in the repository and its result is reported in the PR.
- [ ] The disclosure draft lists every known M1 gap with an owning ticket, or names the gap as waiting for rpg-planner.

## Related Tickets
- TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE

## Related Docs
- docs/plans/systemic_world/roadmap.md (12.3, 12.5)
- docs/plans/systemic_world/v1_disclosure.md

## Related Stored Artifacts
None.

## Related Code Areas
tests/integration/content/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Milestone 1 has no content-alone probe and no disclosure list, and its record needs both.

## Approach
A test that declares a kind in a temporary copy of the content and reads typed records, and a draft list built from the tickets, the roadmap and the gate report.

## Revert Path
Revert the two commits; nothing else reads either file.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
