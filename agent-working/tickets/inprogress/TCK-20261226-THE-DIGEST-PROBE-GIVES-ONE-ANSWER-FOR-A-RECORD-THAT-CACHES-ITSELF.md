---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF
phase: open
date: 2026-12-26
tags: [testing, determinism]
---

# TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF

## Title
The digest probe gives one answer for a record that caches itself

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src none; layers 1

## Request Summary
Source: rpg-planner, 2026-12-26 (the second quests PR). Status: planned for a background worker.

The check that every state field is in the digest asked for a row for `state.resource_nodes[]._readonly_cache` on one head of that PR (host job q885) and called the same row stale on the next head (q890). Nothing about the field had changed.

## Scope
1. The probe treats `_readonly_cache` by its name in every record: it never follows the value, and it always tests it as a changed field, whether the memo is set or None.
2. The allowlist records each path this now reports, under the pattern "derived caches".
3. Tests that a memo that points to its own record and a memo that is None give the same result.

## Out of Scope
- Any change in `src/`, to the digest, or to another row.
- Visiting more than the first record of a list.

## Acceptance Criteria
1. For one record type, a memo that points to the record, one that is None and one that holds another record each report the path as unhashed. The test fails on the code before the change.
2. The probe leaves the memo's value as it found it.
3. The state digest check is green with the new rows, and no other row or pin changes.

## Related Tickets
- TCK-20261103-STATE-DIGEST-MAY-OMIT-FIELDS-THAT-DECISIONS-READ

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/architecture/state_digest_probe.py`
- `tests/architecture/state_digest_allowlist.yaml`
- `tests/architecture/test_state_digest_probe_perturb.py`

## Assumptions / Open Questions
- Expected new path: `state.resource_nodes[]._readonly_cache`; `state.ground_items[]._readonly_cache` may appear too. The check's own output decides.

## Durable state, lifecycle and clocks
None. Test code only.

## Problem
`tests/architecture/state_digest_probe.py:356`: a field that holds a record is followed and not tested. A node's memo points to the node itself, which was already seen, so the path is not reported at all. After `apply.replace` the memo is None and the path is reported as unhashed. The probe looks at the first node only, so its answer depends on whether that node was touched before the sample tick.

## Approach
Handle the memo by name before the probe decides to follow a value.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
