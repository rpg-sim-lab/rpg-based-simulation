---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-A-TEST-THAT-PASSES-ITS-TIME-LIMIT-IS-STOPPED-EVEN-WHEN-THE-ENGINE-CATCHES-ERRORS
phase: open
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-A-TEST-THAT-PASSES-ITS-TIME-LIMIT-IS-STOPPED-EVEN-WHEN-THE-ENGINE-CATCHES-ERRORS

## Title
A test that passes its time limit is stopped even when the engine catches errors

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
files 2; src 0; layers 1

## Request Summary
Source: the scheduled slow run 51711646127 (main a0dfaa799) was cancelled at the job's 240-minute limit and lost the results of 295 tests. Status: open, dispatched to testing-implementer.

## Scope
1. `tests/conftest.py`: the time limit raises something that `except Exception` does not catch (for example `pytest.fail.Exception`, which derives from `BaseException`), with the same message text.
2. The limit fires again at an interval (about 30 s) until the test's call phase ends, for a place that swallows even that. The repeat is switched off as soon as the call phase ends, so that it can never fire inside pytest's own reporting.
3. Tests in `tests/tools/test_conftest_resource_budget.py` that import no `src`: a test body looping in `try/except Exception` is stopped and reported as failed; the test after it still runs and passes.

## Out of Scope
- The job limit (240 min), the split of the slow job, and the 600 s limit itself.
- The engine's `except Exception` blocks (src).

## Acceptance Criteria
- [ ] The new swallow test fails on the old conftest (it runs on past the limit) and passes on the new one.
- [ ] The following test in the same process is unaffected.
- [ ] Setup and teardown behaviour for `off`, `medium` and `large` is unchanged.
- [ ] After the merge, the first complete slow run shows no test above about 630 s (read by testing-planner).

## Related Tickets
- `TCK-20261101-PERF-BENCH-KNOWN-REDS-PARKED-DURING-THE-PAUSE` owns the two tests that go over the limit.
- `TCK-20261006-EXTRA-SLOW-TESTS-LOCAL-RESOURCE-BUDGET` (done): same hook.

## Related Docs
- `docs/testing/test_taxonomy.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/conftest.py` (`timeout_handler`, `pytest_runtest_setup`, `pytest_runtest_teardown`), `tests/tools/test_conftest_resource_budget.py`

## Assumptions / Open Questions
- That a catch-all in the engine swallows the limit is inferred from the times and from reading the code; it was not observed directly.
- `test_perf_mixed_stress` took 580 s on 12-24 and may now reach 600 s: a red there is a real over-limit test, to be triaged, not a fault of this change.

## Durable state, lifecycle and clocks
None: test tooling only.

## Problem
`timeout_handler` raises `TimeoutError` once. `TimeoutError` is an ordinary `Exception`, and the engine has many `except Exception` blocks. When the alarm lands inside one, the error is swallowed and the test runs on without any limit. On 12-23 (run 51427316314) `test_perf_passive_scaling[5000]` and `test_perf_movement[5000]` were stopped at 600 s. On 12-24 (run 51554069710) the same tests ran 2,695 s and 1,375 s under the same 600 s limit and passed. Those two alone are 48 of the 57 extra minutes of that run. So the length of the slow job depends on where the alarm lands.

## Approach
Raise outside the `Exception` tree, and repeat until the call phase ends.

## Revert Path
Revert the one commit; no data or format changes.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
