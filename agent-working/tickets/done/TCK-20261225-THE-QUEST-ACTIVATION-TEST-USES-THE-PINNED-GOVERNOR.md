---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-QUEST-ACTIVATION-TEST-USES-THE-PINNED-GOVERNOR
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-QUEST-ACTIVATION-TEST-USES-THE-PINNED-GOVERNOR

## Title
The quest activation test uses the pinned governor

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
testing-planner, 2026-12-25: `test_quest_starts_in_urban_political` built its kernel without the pinned governor, so its result could follow machine
speed, and it took about 203 s where the pinned run of the same scene took about 10 s.

## Scope
`_build_kernel` in `tests/integration/scenarios/test_content_foundation.py` uses the pinned governor, the sequential executor, audit mode and no frame
pacing. The expected-failure mark stays.

## Out of Scope
Why no quest activates.

## Acceptance Criteria
With `--runxfail` and two hash seeds the quest test still fails with no quest.

## Related Tickets
TCK-20261216-TWO-XFAIL-TESTS-PASS-AND-THEIR-XFAIL-REASONS-ARE-STALE

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- tests/integration/scenarios/test_content_foundation.py

## Assumptions / Open Questions
The other test that uses the helper is skipped, so it was not run.

## Durable state, lifecycle and clocks
None: test setup only.

## Problem
A test whose kernel is not pinned can give another result on another machine, and it paces its frames.

## Approach
Build the kernel as the gate runs do.

## Revert Path
Revert the commit.

## Implementation Notes
The kernel now takes the pinned governor. The reason text of the mark says so.

## Test Summary
The test file with `--runxfail --resource-budget large`, PYTHONHASHSEED 0 and 1, at f6451b678: each run 1 failed (the quest test, "found 0"),
1 passed, 1 skipped. The quest test took 10.7 s and 10.6 s, against about 203 s before. The skipped test, the other user of the helper, was not run.

## Files Changed
- `tests/integration/scenarios/test_content_foundation.py`

## Completion Summary
The quest test runs on a pinned kernel and keeps its expected-failure mark.
