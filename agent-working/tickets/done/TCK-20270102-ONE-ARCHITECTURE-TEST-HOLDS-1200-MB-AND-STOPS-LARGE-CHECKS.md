---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270102-ONE-ARCHITECTURE-TEST-HOLDS-1200-MB-AND-STOPS-LARGE-CHECKS
phase: done
date: 2027-01-02
tags: []
---

# TCK-20270102-ONE-ARCHITECTURE-TEST-HOLDS-1200-MB-AND-STOPS-LARGE-CHECKS

## Title
One architecture test holds 1,200 MB for real, and large checks are stopped for memory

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
files 2; src none; layers 1

## Request Summary
testing-planner, 2027-01-02: host queue job q1550, a normal RPG check, was stopped for memory at 99% of its tests and lost 11 minutes.

## Scope
- The guard reports a large process to the engine instead of filling real memory.
- A second test shows that the engine sees the reported size.
- `host_queue.md` no longer sends large jobs to the 3 GB limit by default.

## Out of Scope
- The four tests that the guard runs.
- A third test process in the check kit.

## Acceptance Criteria
- [x] The guard passes, and turns red when the ceilings of the four tests are set back to 512 MB.
- [ ] A queue job with all of `tests/architecture` shows no memory jump. NOT fully met: the 1.2 GB on top of everything else is gone, but the last minute still rises from 0.4 to 1.2 GB for both processes together. The job's peak was 1,326 MB, under its 2 GB.

## Related Tickets
TCK-20261023-FOUR-TESTS-FAIL-ONLY-IN-A-WIDE-SCOPED-RUN-ORDER-DEPENDENT (made the guard); TCK-20270101-THE-CHECK-KIT-RUNS-ITS-TESTS-IN-TWO-PROCESSES.

## Related Docs
`docs/guides/host_queue.md`

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
`src/engine/observability.py` (read only)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
`tests/architecture/test_rss_bound_tests_pass_in_a_large_process.py:31` on main at 499b5b12a fills 1,200 MB and then runs four tests, for about 20 seconds. Three large queue jobs (q1487, q1544, q1550) stayed near 1.2 GB for both processes together and jumped by more than 1 GB once, near the end. Two processes share 2 GB, so q1550 was stopped.

## Approach
The engine reads its size from `psutil`. The guard's process replaces that one reading with 1,200 MB, as other kernel tests already do.

## Revert Path
Revert the commit.

## Implementation Notes
- The rest of the rise comes from tests that hold the parsed source tree (one such set takes about 220 MB). Left as it is: the whole job fits.

## Test Summary
- Host queue job q1559 on 887ff945d4, all of `tests/architecture`: 406 passed, peak 1,326 MB.
- Control q1560, the same commit with the four ceilings back at 512 MB: the guard fails and all four tests in it fail; the new test of the reported size passes.
- Known gap: the large job that was stopped (q1550) was not run again with the fix; the next large RPG job with 2 GB shows it.

## Files Changed
- `tests/architecture/test_rss_bound_tests_pass_in_a_large_process.py`
- `docs/guides/host_queue.md`

## Completion Summary
The guard reports 1,200 MB to the engine and no longer fills them. Large checks with `tests/architecture` should fit in 2 GB again.
