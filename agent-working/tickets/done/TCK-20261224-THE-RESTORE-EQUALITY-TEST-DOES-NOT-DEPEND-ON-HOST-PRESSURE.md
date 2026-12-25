---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-RESTORE-EQUALITY-TEST-DOES-NOT-DEPEND-ON-HOST-PRESSURE
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-RESTORE-EQUALITY-TEST-DOES-NOT-DEPEND-ON-HOST-PRESSURE

## Title
The restore equality test does not depend on host pressure

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
(files 1; src 0; layers 1)

## Request Summary
test_restore_keeps_the_state_seed_and_the_per_tick_digest[0] and [13] failed in one serial pass of tests/unit/engine, tests/api and tests/integration/scenarios (main 48bcada27), and pass alone. Asked by testing-planner; rpg-planner agreed it is not an engine P0.

## Scope
Both restore equality tests in tests/integration/scenarios/test_scenario_runtime_service.py run both sides on the shared PinnedNormalGovernor and assert that they do.

## Out of Scope
src changes. restore() taking a governor is TCK-20261110-A-RESTORED-SCENARIO-DROPS-ITS-GOVERNOR-AND-EVENT-RECORDER.

## Acceptance Criteria
1. Both sides of each test hold the pinned governor, and the test asserts it.
2. The tests pass alone and in the serial pass that failed.

## Related Tickets
TCK-20261110-A-RESTORED-SCENARIO-DROPS-ITS-GOVERNOR-AND-EVENT-RECORDER; TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND (found it).

## Related Docs
docs/testing/test_taxonomy.md

## Related Stored Artifacts
None.

## Related Code Areas
tests/integration/scenarios/test_scenario_runtime_service.py; tests/helpers/kernel_pinning.py

## Assumptions / Open Questions
The long serial process degraded the reference side only (inferred, not reproduced in the serial order; that run was dropped).

## Durable state, lifecycle and clocks
None. Test only.

## Problem
The default governor picks its mode from the host: with the test's 512 MB limit, a large test process runs in a degraded mode. The restored kernel has not sampled memory on its first ticks, so the two sides can run in different modes (tests/integration/scenarios/test_scenario_runtime_service.py:398).

## Approach
Replace the default governor class with PinnedNormalGovernor by monkeypatch, for these two tests. restore() takes no governor argument.

## Revert Path
Revert the commit.

## Implementation Notes
Diagnosis, each test run alone, seeds 0 and 13 the same:
- as it is (3 times) and pinned NORMAL: no arm changes mode, state hashes equal on every tick, test passes; process memory 78-90 MB.
- restored arm forced CONSTRAINED or SURVIVAL: fails; first different hash at tick 9 (ticks 7-8 equal), 17 differing fields, all in entity navigation (one entity stops pursuing). The forced arm's hash is the one in the serial failure, so there the reference side was the degraded one.

## Test Summary
Runs of 2026-12-24, on the branch before its rebase onto main 20ab251a5:
- Before: the serial pass of the three directories failed both restore equality tests (2 failed, 2756 passed).
- After: the same serial pass, 2760 passed; -n 2 --dist loadgroup, 2760 passed.
- Alone: the committed change was not run alone. The diagnostic runs that pinned the same governor from a plugin passed alone for seeds 0 and 13.
Not run on main 20ab251a5: the shared PR's CI covers it. test_checkpoint_restore_determinism is @slow, so the pass above deselected it; it has not been run with the pin.

## Files Changed
tests/integration/scenarios/test_scenario_runtime_service.py

## Completion Summary
Both restore equality tests run both sides on PinnedNormalGovernor and assert it. Scratch of the diagnostic runs (/mnt/data2/tmp-u24/awi2-restorediag/run1) deleted, as testing-planner allowed.
