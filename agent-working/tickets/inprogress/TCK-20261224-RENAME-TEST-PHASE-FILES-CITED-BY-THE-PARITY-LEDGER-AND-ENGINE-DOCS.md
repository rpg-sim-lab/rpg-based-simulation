---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS
phase: inprogress
date: 2026-12-24
tags: []
---

# TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS

## Title
Rename the test_phase files that the parity ledger or engine docs cite

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R2

## Estimate
files 50; src 0; layers 1

## Request Summary
Third of three PRs of TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST: batches 7 and 8 of its plan (33 files). Filed on testing-planner's instruction, 2026-12-24.

## Scope
Batches 7-8, with the matching lines of docs/parity_ledger and docs/engine. Those paths make the PR an owner merge.

## Out of Scope
Any change to what a test asserts; recorded fixtures, closed tickets, archive docs, stored artifacts and monitoring shards; the two files left in `KNOWN_OFFENDERS` with a comment.

## Acceptance Criteria
- Each renamed file has a unique name that says what it tests, is gone from `KNOWN_OFFENDERS`, and the name-guard test passes.
- Per CI job, passed and skipped counts equal main's last green run.
- Every cited test path in docs/parity_ledger and docs/engine resolves.

## Related Tickets
- TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST (batches 1-3, the plan)
- overlap scan: 2 hits, none duplicate (the other is the sibling ticket for different files; the second concerns something else)

## Related Docs
- docs/engine/architecture_reference.md section 9

## Related Stored Artifacts
None.

## Related Code Areas
tests/, tests/tools/test_file_names_carry_meaning.py

## Assumptions / Open Questions
The two `test_phase5_information_belief_phase.py` files (unit and integration/domains/information) need different new names; match references on the full path.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: file names carry only a build-phase number, against #715 7181423761; no one source line shows it.

## Approach
`git mv` from the plan's tables, one commit per batch.

## Revert Path
Revert the commit of a batch.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
