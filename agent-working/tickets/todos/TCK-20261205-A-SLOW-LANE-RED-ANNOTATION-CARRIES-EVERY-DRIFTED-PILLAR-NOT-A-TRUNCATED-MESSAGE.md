---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261205-A-SLOW-LANE-RED-ANNOTATION-CARRIES-EVERY-DRIFTED-PILLAR-NOT-A-TRUNCATED-MESSAGE
phase: open
date: 2026-12-05
tags: [testing]
---

# TCK-20261205-A-SLOW-LANE-RED-ANNOTATION-CARRIES-EVERY-DRIFTED-PILLAR-NOT-A-TRUNCATED-MESSAGE

## Title
A slow-lane red's annotation carries every drifted pillar, not pytest's truncated message, and the report's UNOWNED annotation names every test

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
AC4 of TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING (#1056) was met on scheduled run 47387037946 (head 9a6e2e5d3, "Slow regression" job 145230109872). That job has 21 annotations, 16 of them per-test. The read surfaced two gaps:
1. `tools/ci_junit_summary.py` annotates from the junit `message` attribute, which pytest cuts short. The frontier_extended s123 annotation ends `[+2 more lines; full report in element text]`, so its NARRATIVE line never reaches the annotation. From this host, annotations are the only readable channel.
2. The slow report's UNOWNED annotation reads "6 failing test(s) ... (UNOWNED): <5 names>" and is cut before the sixth. #390 holds the full set.

## Scope
1. `ci_junit_summary.py`: when the failure element's text is longer than the `message` attribute, the annotation uses the element text. Bound it to the first assertion block, at most ~20 lines and within GitHub's annotation size limit. Escaping is unchanged. Passing and skipped tests are unchanged.
2. `tools/test_architecture/slow_regression_report.py`: the UNOWNED and EXPIRED annotations list every test id. If the text would exceed GitHub's annotation size, the overflow is split into further annotations, never truncated silently.
3. Unit tests for both:
   - a junit case whose message is truncated and whose element text holds three pillar lines gives one annotation carrying all three;
   - a report with 6 UNOWNED tests names all 6.

## Out of Scope
- GitHub's 10-annotations-per-step cap. The corpus step is at it today, and #390 lists the rest.
- The report's verdict and exit status.

## Acceptance Criteria
- [ ] AC1: a truncated-message junit failure annotates with its full first assertion block (unit test).
- [ ] AC2: the report names every UNOWNED or EXPIRED test across one or more annotations (unit test).
- [ ] AC3: `tests/tools/test_ci_junit_summary.py`, `tests/unit/tools/test_slow_regression_report.py` and the slow workflow shape test pass at `-n 1`, on rpg-planner's host slot.
- [ ] AC4 (post-merge): the next tested slow run shows the frontier_extended s123 annotation with all its drifted pillars. Record the run id.

## Related Tickets
- TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING (#1056)
- TCK-20260925-CI-JUNIT-FAILURE-ANNOTATIONS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/ci_junit_summary.py`
- `tools/test_architecture/slow_regression_report.py`

## Assumptions / Open Questions
- Evidence is from testing-implementer's read of job 145230109872 (12-05). testing-planner re-read the annotations: 21 in total, 16 starting with FAILED.

## Durable state, lifecycle and clocks
None. CI output only.

## Problem
A grade red's annotation can lose its later drifted pillars, and the UNOWNED list can lose names. Both are invisible from this host.

## Approach
Annotate from the failure's element text, bounded, and split long report lists instead of truncating them.

## Revert Path
Revert both tool changes and their tests.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
