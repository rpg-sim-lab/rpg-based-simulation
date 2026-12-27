---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF
phase: done
date: 2026-12-26
tags: [testing, determinism]
---

# TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF

## Title
The digest probe gives one answer for a record that caches itself

## Status
DONE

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
- The probe knows `_readonly_cache` by name. It never follows the value; a set memo is changed to None, and a None memo is changed as any other empty field.
- Two rows under "derived caches": `state.resource_nodes[]._readonly_cache` and `state.ground_items[]._readonly_cache`. Both records point the memo at themselves, and a None memo is only computed again, so no decision reads it.
- Written by a background worker in two runs (r20261226155954-8111ff, r20261226161831-40a104; 0.61 USD together). The first run stopped at a refused read of a queue log, which the planner's rulings had asked for. The planner reviewed both commits and wrote these sections.

## Test Summary
- q895 at 92f7716cb (probe change without the rows): 32 passed, 1 failed; the failure named exactly the two missing rows.
- q896 at c7616f81c (final code): 33 passed, both test files.
- q897, control at efe429b48 (the new tests on the old probe, never merged): 2 failed, 19 passed. The cases "itself" and "another" fail there; "none" passes, as the old code already reported a None memo.

## Files Changed
- `tests/architecture/state_digest_probe.py`
- `tests/architecture/state_digest_allowlist.yaml`
- `tests/architecture/test_state_digest_probe_perturb.py`

## Completion Summary
The probe now reports the memo of a record the same way whatever the memo holds, so a pull request that only touches a node or an item no longer flips the row. No source file, digest value or other row changed.
