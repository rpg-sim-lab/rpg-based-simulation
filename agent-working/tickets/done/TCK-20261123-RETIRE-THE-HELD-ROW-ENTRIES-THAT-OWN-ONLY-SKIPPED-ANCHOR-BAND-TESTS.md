---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS
phase: done
date: 2026-11-23
tags: [testing]
---

# TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS

## Title
The twelve held-row slow known-red entries for test_grade_regression anchor-band tests own tests that never run in the slow job, so they are retired at their 2026-11-29 expiry

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
In the last scheduled slow run (run 45068558150, main 19f6ecac8, artifact slow-junit) all 18 `test_grade_within_anchor_band_long_run` params SKIPPED with "Calibration report not found: data/calibration/<key>/quality_report.json", and the fast `test_grade_within_anchor_band` params (200t/500t) are not in that junit at all (the file excludes them from the slow mark). `data/calibration/` is gitignored and no step in .github/workflows/slow-regression.yml fills it (docstring of tests/simulation_quality/test_grade_regression.py, TCK-20260903-WORLD-COMPILE-REPORT-BASELINE-STALENESS); only the non-blocking "SimQ grade-anchor drift (informational)" job in test.yml, on push to main, runs make simq-full-audit-full. So the entries in tools/test_architecture/slow_known_reds.yaml for those 12 tests (ticket TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE, expiring 2026-11-29) match tests that never fail there and appear only as stale mappings. Found by rpg-planner (via lead-planner-u24) and confirmed from the junit by testing-planner; lead-planner has no objection (removing entries that own only skipped tests does not loosen a gate).

## Scope
1. On or after 2026-11-29 remove those 12 entries (9 test_grade_within_anchor_band keys and 3 test_grade_within_anchor_band_long_run keys) from slow_known_reds.yaml. Keep the one corpus entry for test_hero_guild_routing_seed42_1000t_cognition_grade_stability: that corpus test does run.
2. Update tests/unit/tools/test_slow_regression_report.py to match: drop test_real_file_owns_each_held_v1_anchor_key_under_the_held_rows_ticket and its HELD_V1_KEYS table, or reduce the test to assert the keys are unowned. This is a changed existing expectation: it needs an owner yes on #715 before the edit.
3. State the junit evidence in the PR notes.

## Out of Scope
- Measuring drift in the slow job: that needs a calibration step in slow-regression.yml, a larger change that is not proposed.
- The SIMQ-V1 held-rows ticket itself (its cause work stays rpg's).
- The test_corpus_diversity entries.

## Acceptance Criteria
1. The slow report lint is clean and the real-file tests pass without the 12 entries.
2. The corpus hero_guild cognition entry and its pin test are unchanged.
3. The owner's yes for the changed test is logged before the push.

## Related Tickets
- TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
- TCK-20260903-WORLD-COMPILE-REPORT-BASELINE-STALENESS

## Related Docs
- tests/simulation_quality/test_grade_regression.py (module docstring)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/test_architecture/slow_known_reds.yaml
- tests/unit/tools/test_slow_regression_report.py

## Assumptions / Open Questions
- If the held rows are re-anchored or the calibration step is added before 2026-11-29, this ticket is re-read, not applied.

## Durable state, lifecycle and clocks
Due on or after 2026-11-29 (the entries' expiry).

## Implementation Notes
Applied /data/vboxuser/testing-planner-notes/retire_held_rows_proposed.diff exactly (sha256 b269e15fd7b4e84cfb36ce32bc2d7409ebdf403a2ec53bd7495372201f15575d), approved by the owner in #715 7250851511, on origin/main 001ba6538. The 12 entries are removed. The per-key pin test now asserts those keys are unowned (test_real_file_no_longer_owns_a_held_v1_anchor_band_key). The corpus hero_guild cognition entry and its pin test are unchanged by this commit. Pytest ran on taskset -c 0-3 with --basetemp on /data. Docs search: no required doc; the two candidates only name the file path and stay correct.

## Test Summary
test_slow_regression_report.py, test_slow_regression_report_golden.py and test_known_reds.py (tests/unit/tools): 130 passed.

Evidence for the PR notes: in runs 46189810344, 45990089653 and 45807737357 all 18 long_run params skipped with "Calibration report not found", and the junit has no 200t or 500t params. This is NOT a sign those tests pass: push drift job 141177884381 on 001ba6538 shows all 9 band tests failing, and the 3 long_run keys have no CI measurement.

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (12 entries removed)
- tests/unit/tools/test_slow_regression_report.py (the held-key pin test now asserts unowned)

## Completion Summary
Retired the 12 anchor-band entries that own only tests the slow job never runs. The slow job does not measure these keys, so their grade drift is visible only in the informational drift job. The held-rows cause work stays open with rpg.
