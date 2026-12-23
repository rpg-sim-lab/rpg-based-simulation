---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS
phase: open
date: 2026-12-23
tags: [observability, testing]
---

# TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS

## Title
Replace the recorded `kernel_runs.jsonl` with live checks

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner decision, #1093 7974747131: delete the recorded kernel-run fixture and check two live runs per world instead. Built by rpg-implementer-2.

## Scope
- Delete `tests/fixtures/event_extractor_characterization/kernel_runs.jsonl`.
- Per world: both runs finish, rows equal between two hash seeds, 200 rows in LIGHT mode; all_off_normal, all_off_light and off_ENABLE_PUSH_EVENT_SHAPERS_PHASE2 emit on at least 50 of 200 ticks; as_built equals default_flags, with the rollback variables cleared in the subprocess.
- Hand-built tests for `body_died` and `combat_damage` under all_off_light.

## Out of Scope
Any src change; `unit_corpus.jsonl` (stays pinned); an event-count assertion for the other configs.

## Acceptance Criteria
1. The fixture is gone and nothing reads it.
2. The assertions above pass.
3. Each new assertion has one proof that it turns red.

## Related Tickets
TCK-20261028-EVENT-EXTRACTOR-CHARACTERIZATION-TESTS

## Related Docs
None changed; the module docstring states what is and is not caught.

## Related Stored Artifacts
`agent-working/staging_artifacts/TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS/`

## Related Code Areas
`tests/unit/observability/test_event_extractor_characterization.py`, `tests/unit/observability/extractor_characterization/corpus.py`

## Assumptions / Open Questions
Stated to the owner: this loosens a check. A change of event output that shows only in real runs is no longer caught automatically; the next extractor refactor compares base and head by hand.

## Durable state, lifecycle and clocks
None: test code only.

## Problem
The fixture was re-recorded 22 times, 19 of them with no extractor change, and no re-record led to a defect fixed in that commit (#1093 7974747131).

## Approach
Run each world twice per test session and assert properties of the rows, not a committed copy of them. Pin the two events that the fixture alone covered with hand-built cases.

## Revert Path
Revert the PR: the fixture and its two tests return.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
