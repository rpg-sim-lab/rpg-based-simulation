---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261129-SLOW-KNOWN-REDS-RETIRE-THE-THREE-EXPIRED-POPULATION-STABILITY-ENTRIES
phase: done
date: 2026-11-29
tags: [testing]
---

# TCK-20261129-SLOW-KNOWN-REDS-RETIRE-THE-THREE-EXPIRED-POPULATION-STABILITY-ENTRIES

## Title
Retire the three population_stability flaky entries in slow_known_reds.yaml that expired on 2026-11-04

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Three flaky entries (ticket TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2) expired on 2026-11-04: test_population_stability[frontier_marches], test_population_stability[urban_political] and test_generated_frontier_3_42_extended_population_stability. Read from the slow-junit artifacts of main runs, 52 runs with a junit, 49 shas, 2026-10-30 to 2026-11-28: the first two passed 52 of 52; the third passed 50 and failed 2 (run 41029975115, de5a223ca, 10-30: trial 2, alive 25/44 at tick 700, floor 26.4; run 41810184066, 36d4fd78e, 11-04: trial 1, alive 23/44). 42 runs with a junit after the last failure; the third test has passed since. An expired entry already counts a failure as red, the same as no entry, so removal changes no report result. Keeping the tests covered would need a re-date, which loosens the gate.

## Scope
1. Apply /data/vboxuser/testing-planner-notes/retire_population_stability_proposed.diff (sha256 95e36fb2bde8303cf927c49c19a19ef3cde99c77d31bb4673d0bb444aa74a0ea): remove the three entries, and change test_real_file_gives_each_population_stability_test_its_own_entry_before_the_catch_all to test_real_file_no_longer_owns_a_population_stability_test (asserts each of the three is unowned).
2. The changed test is a changed expectation: it needs an owner yes on #715 before the edit.

## Out of Scope
- Any other entry, any floor or budget in test_corpus_diversity.py, and the cause of the two generated_frontier_3_42 population collapses.

## Acceptance Criteria
1. The three entries are gone; test_slow_regression_report.py, test_slow_regression_report_golden.py and test_known_reds.py pass.
2. The PR notes give the history above, including the two failures.
3. The owner's yes for the changed test is logged before the edit.

## Related Tickets
- TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2
- TCK-20261011-DEFAULT-RUN-ID-CANNOT-COLLIDE-ACROSS-SAME-SEED-PROCESSES (done; one of the entries' two stated causes)
- TCK-20261015-FRONTIER-3-42-EXTENDED-POPULATION-STABILITY-NEEDS-LARGE-BUDGET (done)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- tools/test_architecture/slow_known_reds.yaml
- tests/unit/tools/test_slow_regression_report.py

## Assumptions / Open Questions
- Removal does not claim the third test cannot fail again: the entries' other stated cause (the throttled kernel, by design) is unchanged. A new failure reports as UNOWNED.
- Runs whose junit artifact is gone, and runs where the job was skipped, are not in the counts.

## Durable state, lifecycle and clocks
None.

## Implementation Notes
Applied /data/vboxuser/testing-planner-notes/retire_population_stability_proposed.diff exactly (sha256 95e36fb2bde8303cf927c49c19a19ef3cde99c77d31bb4673d0bb444aa74a0ea). The owner's yes for the removal and the changed test, #715 7251323810, was logged before the edit. The three entries are removed and the pin test now asserts each of the three tests is unowned (test_real_file_no_longer_owns_a_population_stability_test). Docs search: see Completion Summary.

## Test Summary
test_slow_regression_report.py, test_slow_regression_report_golden.py and test_known_reds.py (tests/unit/tools) on taskset -c 0-3, --basetemp on /data: 130 passed.

History for the PR notes, as testing-planner read it from the slow-junit artifacts of main runs (52 runs with a junit, 49 shas, 2026-10-30 to 2026-11-28): test_population_stability[frontier_marches] and test_population_stability[urban_political] passed 52 of 52. test_generated_frontier_3_42_extended_population_stability passed 50 and failed 2: run 41029975115 (de5a223ca, 10-30; trial 2, alive 25/44 at tick 700, floor 26.4) and run 41810184066 (36d4fd78e, 11-04; trial 1, alive 23/44). The cause of those two population collapses is unknown. 42 runs with a junit followed the last failure and the test passed in them. Runs whose junit artifact is gone, and runs where the job was skipped, are not counted. Lead-planner read 5 of the 52 runs (#715 7251323810). The implementer did not re-read any run.

Removal does not claim the third test cannot fail again. A new failure reports as UNOWNED.

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (3 entries removed)
- tests/unit/tools/test_slow_regression_report.py (the pin test now asserts unowned)

## Completion Summary
Retired the three population_stability entries that expired on 2026-11-04. An expired entry already counted a failure as red, so no report result changes. The cause of the two generated_frontier_3_42 collapses is unknown and is not covered here. Docs search found no required doc.
