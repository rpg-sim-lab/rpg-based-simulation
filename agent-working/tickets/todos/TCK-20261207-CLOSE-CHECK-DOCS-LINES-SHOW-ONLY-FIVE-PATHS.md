---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261207-CLOSE-CHECK-DOCS-LINES-SHOW-ONLY-FIVE-PATHS
phase: open
date: 2026-12-07
tags: [delivery, process-improvement]
---

# TCK-20261207-CLOSE-CHECK-DOCS-LINES-SHOW-ONLY-FIVE-PATHS

## Title
The close check's docs lines say how many paths they flag, not only the first five

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P3

## Request Summary
Found in the TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES replay rerun (S9 #1045 7474528552). lead-planner-u24 asked for its own ticket. `tools/gate_checks/post_close_check.py` lists at most 5 paths in a flag's detail (`uncovered[:5]` in condition 5 reverse, `missing[:5]` in forward, and the same in a few other lines) and never gives the total. When rule (a) cleared #1019's 5 generated views, 5 other undeclared docs appeared that had been hidden before. A reader can't tell whether a flag lists everything.

## Scope
- In every `[:5]` detail in post_close_check.py, add the total when it is larger: "… (+N more, M total)". The full list goes to the step summary's details block, or the JSON output if the report has one.

## Out of Scope
- Changing what is flagged.

## Acceptance Criteria
1. A flag with 7 paths shows 5 names and "+2 more, 7 total". A flag with 5 or fewer is unchanged.
2. A test for each changed line.

## Related Tickets
- TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES (found in its replay)
- TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
- tools/gate_checks/post_close_check.py
- tests/tools/test_post_close_check.py

## Assumptions / Open Questions
- Starts after the REVERSE ticket's PR merges (same file).

## Durable state, lifecycle and clocks
N/A: report-only CI tooling.

## Problem
Flags cut at 5 paths hide how many docs are really undeclared.

## Approach
Append a count when the list is cut.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
