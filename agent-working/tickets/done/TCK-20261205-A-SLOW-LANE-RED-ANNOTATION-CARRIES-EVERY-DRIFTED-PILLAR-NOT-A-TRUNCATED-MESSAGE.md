---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261205-A-SLOW-LANE-RED-ANNOTATION-CARRIES-EVERY-DRIFTED-PILLAR-NOT-A-TRUNCATED-MESSAGE
phase: done
date: 2026-12-05
tags: [testing]
---

# TCK-20261205-A-SLOW-LANE-RED-ANNOTATION-CARRIES-EVERY-DRIFTED-PILLAR-NOT-A-TRUNCATED-MESSAGE

## Title
A slow-lane red's annotation carries every drifted pillar, not pytest's truncated message, and the report's UNOWNED annotation names every test

## Status
DONE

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
- [x] AC1: a truncated-message junit failure annotates with its full first assertion block (unit test).
- [x] AC2: the report names every UNOWNED or EXPIRED test across one or more annotations (unit test).
- [x] AC3: `tests/tools/test_ci_junit_summary.py`, `tests/unit/tools/test_slow_regression_report.py` and the slow workflow shape test pass at `-n 1`, on rpg-planner's host slot.
- [ ] AC4 (post-merge; open at close): the next tested slow run shows the frontier_extended s123 annotation with all its drifted pillars. Record the run id.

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
- Cause, report side: not GitHub. `slow_regression_report.run_report` built the UNOWNED and EXPIRED reasons from `ids[:5]`. Now `named_reasons()` names every id, and splits into "(part i/k)" reasons when one would pass `REASON_MAX_CHARS` (4000). Each reason is still one `::error` line, and the exit status still depends only on whether any reason exists, so the verdict is unchanged.
- Cause, junit side: CI's pytest (9.2.0 per uv.lock; 9.0.2 locally, which does not do it) cut the `message` attribute of a long assertion and appended "[+2 more lines; full report in element text]". `ci_junit_summary._testcase_message` now takes the first run of `E` lines from the element text (pytest's exception lines, prefix removed). It uses that block when it is longer than the attribute, bounded to `FIRST_BLOCK_MAX_LINES` (20) lines and `FIRST_BLOCK_MAX_CHARS` (4000) characters, each cut marked. The traceback frames are never annotated. With no `E` line, or a shorter block, the attribute stays. Escaping is unchanged.
- Side effect, stated: `test.yml`'s fast lanes use the same tool. An ordinary failure whose `E` block adds pytest's `+ where ...` lines now shows those lines in its annotation too, bounded the same way.

## Test Summary
- On rpg-planner's HOST FREE (2026-12-05, after lane B's read ended at 14:08:11): the busy gate returned rc 0 with about 4.4 GB available. Then `pytest tests/tools/test_ci_junit_summary.py tests/unit/tools/test_slow_regression_report.py tests/static/test_ci_slow_workflow_shape.py -n 1 -q -p no:cacheprovider` gave 139 passed in 2.81 s (rc 0). Of these, 8 tests are new: 4 junit-summary and 4 report.
- AC1 is covered by `test_a_truncated_message_is_annotated_with_every_drifted_pillar_from_the_element_text`, plus the line-bound, character-bound and attribute-fallback tests.
- AC2 is covered by `test_an_unowned_reason_names_all_six_tests_not_the_first_five`, `test_an_expired_reason_names_every_test` and the two `named_reasons` split tests.
- Not verified locally: the exact form of pytest 9.2.0's message truncation (only 9.1.1 is in the uv cache). The fix does not depend on it, because it reads the element text's `E` lines. AC4 checks it on CI after the merge.

## Files Changed
- tools/ci_junit_summary.py (first assertion block from the element text, bounded)
- tools/test_architecture/slow_regression_report.py (named_reasons: every UNOWNED/EXPIRED id, split not cut)
- tests/tools/test_ci_junit_summary.py (4 tests: the FE123-shaped truncated failure, line bound, character bound, attribute fallback)
- tests/unit/tools/test_slow_regression_report.py (4 tests: six UNOWNED named, split parts name each id once, single reason when it fits, EXPIRED named)

## Completion Summary
Done by hand-close on 2026-12-05 (batch_hand_close). Two fixes:
- `ci_junit_summary.py` now annotates a failure with its first assertion block, taken from the element's `E` lines, whenever that block is longer than the `message` attribute. The block is capped at 20 lines and 4000 characters, and escaping is unchanged.
- `slow_regression_report.py` names every UNOWNED and EXPIRED test. A list too long for one annotation is split into "(part i/k)" annotations instead of being cut at five.

Side effect: the fast lanes in test.yml use the same tool, so their annotations will also carry pytest's `+ where` lines, under the same caps. No doc states where the annotation text comes from (docs_search: its only "required" hits are a `run_report` name collision with src/observability), so no doc changed.

Open: AC4, a post-merge read of the next tested slow run's frontier_extended s123 annotation.
