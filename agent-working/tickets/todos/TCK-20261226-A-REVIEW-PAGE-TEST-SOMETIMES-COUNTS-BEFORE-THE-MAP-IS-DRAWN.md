---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-A-REVIEW-PAGE-TEST-SOMETIMES-COUNTS-BEFORE-THE-MAP-IS-DRAWN
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-REVIEW-PAGE-TEST-SOMETIMES-COUNTS-BEFORE-THE-MAP-IS-DRAWN

## Title
A review page test sometimes counts the drawings before the map is drawn

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 1; src none; layers 1

## Request Summary
On main 059e9d805 (run 51951737261, first attempt) the test "the review page > draws through the same functions as the live map" failed with "expected 1 to be greater than 1". The second attempt on the same commit passed. That commit changed no frontend file.

## Scope
Make the test wait for the drawing it counts. Prove the cause first.

## Out of Scope
The review page itself, unless the cause is there.

## Acceptance Criteria
- The cause is named with evidence (for example the failure made repeatable by a delay).
- The test still fails when the review page stops using the shared drawing functions.
- 50 runs in a row pass.

## Related Tickets
None. The test came with #1390.

## Related Docs
None

## Related Stored Artifacts
None

## Related Code Areas
frontend/src/test/ReviewApp.test.tsx, frontend/src/review

## Assumptions / Open Questions
Likely, not checked: the helper returns as soon as the slider is on the page, and the first drawing runs a moment later.

## Durable state, lifecycle and clocks
None

## Problem
A test that fails by chance turns main red and holds up merges.

## Approach
Wait until each drawing function was called again, instead of counting at once.

## Revert Path
Revert the one commit.

## Implementation Notes
Raise the priority if it fails again on another PR.

## Test Summary
Not started

## Files Changed
None

## Completion Summary
Not started
