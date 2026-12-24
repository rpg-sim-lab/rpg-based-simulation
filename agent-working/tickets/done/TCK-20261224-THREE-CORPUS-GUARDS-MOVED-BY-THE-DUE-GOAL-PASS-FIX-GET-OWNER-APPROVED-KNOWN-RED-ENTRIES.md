---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THREE-CORPUS-GUARDS-MOVED-BY-THE-DUE-GOAL-PASS-FIX-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THREE-CORPUS-GUARDS-MOVED-BY-THE-DUE-GOAL-PASS-FIX-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES

## Title
Three corpus guards moved by the due-goal-pass fix get owner-approved known-red entries until 2027-01-31

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Source: owner decision #1093 8017110746 (2026-12-24, asked by rpg-planner); status: ready to prepare, merges right after PR #1264. An exception to #1093 7609112756 because the owner asked for it. The fix in #1264 turns three slow guards red; without entries main's slow run reports them as unowned.

## Scope
1. Three exact-id entries in `tools/test_architecture/slow_known_reds.yaml`, prefix `tests.unit.worldassembly.test_corpus_diversity::`, NARRATIVE score on main 282d72a37 -> fix 04bd65ffe (host job q376):
   - `test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability`: 2.95 -> 2.21 (pin 2.82)
   - `test_frontier_extended_seed42_200t_narrative_grade_stability`: 2.98 -> 2.07 (pin 2.98)
   - `test_frontier_marches_seed42_200t_narrative_grade_stability`: 3.80 -> 2.65 (pin 3.53)
   Each: ticket TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN, owner rpg-planner-ubuntu, added_on 2026-12-24, expires_on 2027-01-31, kind broken. The note gives the cause (#1264), the values, the owner comment 8017110746 and "removed when the re-pin lands".
2. `tests/unit/tools/test_slow_regression_report.py`: pin each of the three as owned only by its exact entry citing 8017110746, extending the test that #1251 added; correct any "stays unowned" list that names one of them; show that a neighbouring guard stays unowned.

## Out of Scope
Any SimQ pin, scorer or guard change. The perf entries (#1257).

## Acceptance Criteria
- Each of the three guards matches its own entry; every other test in test_corpus_diversity.py keeps the owner it had; the lint is clean.
- tests/unit/tools/test_slow_regression_report.py passes in CI.
- The PR merges after #1264, not before.

## Related Tickets
- TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN (owns the reds)
- TCK-20261223-THREE-CORPUS-GUARDS-MOVED-BY-R3B-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES (precedent, #1251)

## Related Docs
- docs/testing/regression_policy.md (13.6)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/test_architecture/slow_known_reds.yaml
- tests/unit/tools/test_slow_regression_report.py

## Assumptions / Open Questions
- While an entry stands it hides any other failure of the same test, COMBAT included for the first one (told to the owner).
- #1257 changes other entries in the same file; whichever merges second takes main in.

## Durable state, lifecycle and clocks
The entries expire on 2027-01-31; after that each red counts as EXPIRED.

## Problem
The fix moves three slow grade guards out of their pins, and the pins are re-measured once, after the landing chain.

## Approach
Three exact-id broken entries under the re-pin ticket, pinned by a test to the owner's decision.

## Revert Path
Revert the PR; the three guards become unowned reds.

## Implementation Notes
Three entries appended to the yaml. In the test file, the three guards left the two "stays unowned" lists, and two parametrized tests pin the new owners and three unowned neighbours. #1264 merged as 44fa51f775eddd33d47aaae7d26f6bc16816ee89 and was brought in by merge.

## Test Summary
- Owner per test, main against this branch, all 28 tests of test_corpus_diversity.py: only the three named guards changed; `lint_known_reds` returns no problem.
- CI run 51489567608 on 0b6db8043 (ready for review): all jobs green; `tests/unit/tools` 1721 passed / 1 skipped, three more than the 1718 / 1 of PR #1266's run (six new cases, three removed list entries).

## Files Changed
- tools/test_architecture/slow_known_reds.yaml
- tests/unit/tools/test_slow_regression_report.py

## Completion Summary
The three corpus guards moved by #1264 have exact-id broken entries under the re-pin ticket until 2027-01-31 (owner #1093 8017110746). Each entry hides any other failure of the same test while it stands.
