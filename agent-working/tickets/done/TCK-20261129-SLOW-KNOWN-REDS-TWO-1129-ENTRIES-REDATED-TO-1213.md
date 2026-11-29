---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261129-SLOW-KNOWN-REDS-TWO-1129-ENTRIES-REDATED-TO-1213
phase: done
date: 2026-11-29
tags: [testing]
---

# TCK-20261129-SLOW-KNOWN-REDS-TWO-1129-ENTRIES-REDATED-TO-1213

## Title
Re-date the two remaining 2026-11-29 slow known-red entries to 2026-12-13

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Request Summary
Two entries in tools/test_architecture/slow_known_reds.yaml expire on 2026-11-29 and their tests are still red (latest slow run with a junit: 46189810344, 6331ff211). The owner re-dated both to 2026-12-13 (#715 7250856410): (a) test_hero_guild_routing_seed42_1000t_cognition_grade_stability (TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE); (b) test_urban_political_selfmodel_probe_seed42_200t_social_world_grade_stability (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT). From 2026-11-30 UTC they report EXPIRED on main until this merges.

## Scope
1. Apply /data/vboxuser/testing-planner-notes/redate_two_entries_on_top.diff (sha256 6482ac1983eae5d36e950050eb1f87825bbc2f2454cc9a25d61f2bdd44fa3bc1) as its own commit, after the 12-entry removal commit: expires_on and an appended note citing 7250856410 on both entries, and the one pinned literal "2026-11-29" to "2026-12-13" in test_real_file_owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_id.
2. The literal is a changed test expectation that 7250856410 does not name: lead-planner puts it to the owner with the push ask. No push before that yes.

## Out of Scope
- Any other assertion, any anchor, the rpg tickets' own dated lines (rpg-planner), the stale population_stability entries.

## Acceptance Criteria
1. Both entries read expires_on 2026-12-13 and cite 7250856410; nothing else in the entries changes.
2. test_slow_regression_report.py, test_slow_regression_report_golden.py and test_known_reds.py pass.
3. The owner's yes naming the pushed sha and the changed literal is logged on #715 before the push.

## Related Tickets
- TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS (rides the same PR; its AC2 "unchanged" describes its own commit)
- TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261031-SLOW-KNOWN-REDS-HELD-ROWS-EXPIRY-REDATED-TO-1129 (the previous re-date)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- tools/test_architecture/slow_known_reds.yaml
- tests/unit/tools/test_slow_regression_report.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
Both entries expire after 2026-12-13.

## Implementation Notes
Applied /data/vboxuser/testing-planner-notes/redate_two_entries_on_top.diff exactly (sha256 6482ac1983eae5d36e950050eb1f87825bbc2f2454cc9a25d61f2bdd44fa3bc1) as its own commit after the 12-entry removal. Both entries read expires_on 2026-12-13 with an appended note citing #715 7250856410, and the one pinned literal in test_real_file_owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_id moved from 2026-11-29 to 2026-12-13. Docs search: no required doc.

## Test Summary
test_slow_regression_report.py, test_slow_regression_report_golden.py and test_known_reds.py (tests/unit/tools) on taskset -c 0-3, --basetemp on /data: 130 passed.

AC1 and AC2 are met. AC3 is still pending: no owner yes naming the pushed sha and the changed literal is logged on #715 yet. 7250856410 does not name the literal. No push happens before that yes.

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (2 entries: expires_on and note)
- tests/unit/tools/test_slow_regression_report.py (1 pinned date literal)

## Completion Summary
The two remaining 2026-11-29 entries are re-dated to 2026-12-13. Closed with AC3 pending: the owner's yes for the push, naming the sha and the changed literal, must be logged on #715 first.
