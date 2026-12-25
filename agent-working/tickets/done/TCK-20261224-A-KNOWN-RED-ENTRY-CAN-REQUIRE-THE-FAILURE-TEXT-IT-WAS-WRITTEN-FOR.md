---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-A-KNOWN-RED-ENTRY-CAN-REQUIRE-THE-FAILURE-TEXT-IT-WAS-WRITTEN-FOR
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-A-KNOWN-RED-ENTRY-CAN-REQUIRE-THE-FAILURE-TEXT-IT-WAS-WRITTEN-FOR

## Title
A known-red entry can name the failure text it was written for, so that a crash in the same test still turns the slow run red

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Source: testing-planner, 2026-12-24, agreed with rpg-planner. Status: ready, for the shared PR of 2026-12-25.

An entry in the slow run's known-red list matches a test by its name only. The entries for the corpus score tests were written because a score left its pin, but they also hide a crash, a timeout or any other failure of the same test.

## Scope
1. Two optional fields for the slow registry, `message_contains` and `message_excludes` (lists of texts). An entry with them owns a red only if the failure message has one of the first and none of the second. Otherwise the search goes on, and with no other entry the red is UNOWNED.
2. The slow regression report passes the failure message to the matcher.
3. The lint accepts both fields in the slow registry only, and rejects an empty list and an empty text. Shadowing: an entry with either field does not shadow a later one.
4. Add the fields to the existing entries of the corpus score tests (names ending in `_grade_stability`), with the texts each test shape can print with its present anchor: "drifted beyond anchor band" and "drifted beyond evidence-derived score tolerance"; for `test_urban_political_seed123_500t_cognition_grade_stability`, a single-pillar test with no score header, "drifted beyond anchor band" and "outside tolerance of anchor_score="; for the two `test_simq_routing_*_cognition` tests (no-data anchor) "pillar gained data". All eight exclude "contract failure" and "threshold changed", which can stand under the band header.
5. The unmatched message is visible in the report, so that a reader sees why a listed test is unowned.

(Scope 1, 3 and 4 and criterion 1 changed by testing-planner, 2026-12-24, during the work.)

## Out of Scope
- One entry for all score tests: that is an owner decision (asked on 2026-12-25).
- Entries of other tests, dates and owners.
- The rpg gate registry.

## Acceptance Criteria
1. Planted: a listed score test that fails with a score text is KNOWN; the same test with a crash, a timeout, an empty message, a contract failure alone and a contract failure together with a moved score is UNOWNED each time.
2. An entry without the field behaves as before.
3. The two texts are checked against the assertion texts in the test file, so that a rewording there turns a test red.
4. The failure messages of a real slow run (the junit artifact of a run that had these reds) are matched: every one that was KNOWN because of a score stays KNOWN. The run is named.

## Related Tickets
- TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN

## Related Docs
- `docs/testing/regression_policy.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/known_reds.py`
- `tools/test_architecture/slow_regression_report.py`
- `tools/test_architecture/slow_known_reds.yaml`
- `tests/unit/tools/test_known_reds.py`, `tests/unit/tools/test_slow_regression_report.py`

## Assumptions / Open Questions
- A score that loses all its data fails with the "anchor band" text, so it stays covered by the entry. The SimQ nightly lists those cells.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
A known-red entry hides every failure of its test, also a crash: the matcher compares the name only (`tools/test_architecture/known_reds.py:234` before this change).

## Approach
An optional text condition on the entry, read from the failure message that the report already has.

## Revert Path
Revert the one commit; entries match by name again.

## Implementation Notes
- An empty message is judged and matches no text, so it is UNOWNED. An id with no message at all (carried over from an earlier run for a step that did not report) matches by name, so that it does not turn UNOWNED without a new run.
- The two header texts of the scope did not fit every score test. The no-data cognition pair prints neither as its own reason, and the single-pillar 500-tick urban test has no score header. The header "drifted beyond anchor band" also stands above contract failures and changed thresholds, hence `message_excludes`.
- The ticket draft tool still matches by name when it refuses a second entry for a test. Left as it is.

## Test Summary
- Host queue q453: 193 passed, 1 failed. The failure was real: the single-pillar urban test never prints the score header. Entry and test fixed.
- Host queue q454 (matcher, report, golden report and ticket draft unit files): 194 passed.
- AC4, ids before (name match, main) and after (name and message), from the junit artifacts:
  - Run 51554069710 (a8d691181): 5 of 5 KNOWN before and after: behavioral_5k; frontier_extended_seed42_200t_narrative, frontier_living_world_seed123_200t_combat_narrative, frontier_marches_seed42_200t_narrative, generated_frontier_3_42_seed123_200t_combat_narrative (grade_stability).
  - Run 50603342732 (156536773): 3 of 3 KNOWN before and after: behavioral_5k; simq_routing_test_seed42_500t_cognition and _1000t_cognition (grade_stability).
  - Run 51293354072 (1f2487adb): 5 of 5 KNOWN before and after: test_perf_movement[5000], behavioral_5k; frontier_living_world_seed123_200t_combat_narrative, urban_political_seed123_500t_cognition, urban_political_seed42_1000t_social (grade_stability).

## Files Changed
- `tools/test_architecture/known_reds.py`, `slow_regression_report.py`, `slow_known_reds.yaml`
- `tests/unit/tools/test_known_reds.py`, `test_slow_regression_report.py`
- `docs/testing/regression_policy.md`

## Completion Summary
A known-red entry of the slow registry can name the failure texts it owns and excludes; the eight corpus score entries do. A crash, a timeout or a contract failure in one of those tests is now UNOWNED, and the report says why. No entry was added.
