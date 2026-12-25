---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT
phase: done
date: 2026-12-25
tags: [testing, documentation]
---

# TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT

## Title
The M1 content-alone probe test and the first draft of the M1 disclosure list

## Status
DONE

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
- [x] The probe test is in the repository and its result is reported in the PR.
- [x] The disclosure draft lists every known M1 gap with an owning ticket, or names the gap as waiting for rpg-planner.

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
Revert the squash commit; nothing else reads either file.

## Implementation Notes
The fight case was red twice before it passed; the two declaration changes and why are in TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS. The gap it exposed is row G9 of the disclosure.

## Test Summary
tests/integration/content/test_a_kind_declared_only_in_content_perceives_eats_and_fights.py: 7 passed (7.6 s), on branch codebase-test-kind-and-m1-disclosure.
Known gap: "fights" is shown only for a kind with a medium safety need (TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN), and the probe has not run on the record commit.

## Files Changed
The test above; docs/plans/systemic_world/m1_disclosure.md; TCK-20261115 moved to inprogress with its plan, investigation and test plan; TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE and TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS gain a line each.

## Completion Summary
The probe is in the repository and passes; the disclosure draft lists the known M1 gaps with their tickets. The record commit run and rpg-planner's sign-off of the record stay with the two open tickets.
