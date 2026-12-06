---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261205-THE-FOUR-CORPUS-REDS-FILED-AS-FLAKY-ARE-RE-OWNED-AS-BROKEN
phase: done
date: 2026-12-05
tags: [testing]
---

# TCK-20261205-THE-FOUR-CORPUS-REDS-FILED-AS-FLAKY-ARE-RE-OWNED-AS-BROKEN

## Title
Re-own the four corpus grade reds filed as flaky as broken, under their real owning tickets

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P1

## Request Summary
On 2026-11-23 testing-planner filed four corpus grade tests as `kind: flaky` under TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2, expiring 2026-12-15. That was a misread: their "passes" were gate skips (runs 44947428405 and 44967781810).

rpg-planner ruled on 2026-12-05 that all four are deterministic anchor drifts and named an owner for each. The owner answered "Yes" to Q1, Q2 and Q3 in #1045 7441616188.

## Scope
In `tools/test_architecture/slow_known_reds.yaml`, edit the four existing entries in place. Each becomes `kind: broken`, `owner: rpg-planner`, `expires_on: "2026-12-31"`. `added_on` stays as it is. Each note is replaced by the new owner and cause, citing 7441616188:
1. `...::test_urban_political_seed123_1000t_social_economy_grade_stability` goes under TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED.
   - ECONOMY moves with the caravan road fix (0.478 → 0.360, anchor 0.497; S9 7416705302; #1045 7417469589 item 3).
   - The entry also owns the SOCIAL red on main (35.6 vs 53.8). One re-measure re-anchors both pillars after #1068.
2. `...::test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability` goes under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT.
   - ubuntu's Brief A class read is #1045 7439406332 and 7439409494: a07 is intended (02a step clock), and a12 is a lawful combination.
   - Ruling: re-anchor at main's value. ubuntu measures it under rpg-planner's own owner ask.
3. `...::test_frontier_extended_seed42_200t_narrative_grade_stability` goes under the same SIMQ-ANCHOR-REDS ticket.
   - Brief A: intended (touch a05 and step clock a07). NARRATIVE 1.43 vs anchor 2.28 on main.
   - It may go green after #1068. In that case it is retired after the first post-merge slow run.
4. `...::test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability` goes under TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK.
   - Its AC3 rides rpg PR #1069.
   - Red on main since fbc9e2f0e: PROGRESSION A vs B, NARRATIVE S vs A. Re-read after the pace tune.

In `tests/unit/tools/test_slow_regression_report.py`:
5. Q2 (a): replace `test_real_file_owns_each_flaky_corpus_guard_as_flaky_under_the_throttle_ticket` and `FLAKY_CORPUS_GUARDS` with a test that asserts each of the four ids is owned `broken` under its new ticket, expiring 2026-12-31. Give the test and the constant descriptive names.
6. Q2 (b): in `test_real_file_has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor`, remove `frontier_extended_seed42_200t_narrative` from the parametrize list. Add a comment in the UP42 form: "owned broken under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT (owner #1045 7441616188 Q1, exemption Q2 (b))".

Close TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 in the same PR (Q3). It owns no entry after items 1–4. Its completion summary states the misread and this re-ownership.

## Out of Scope
- Any anchor change: rpg-planner and ubuntu own the GF123 and FE42 re-anchor ask.
- Any other entry.

## Acceptance Criteria
- [ ] AC1: the yaml diff is exactly the four entries' kind, ticket, owner, expires_on and note fields. The lint passes.
- [ ] AC2: the test diff is exactly items 5–6.
- [ ] AC3: `tests/unit/tools/test_slow_regression_report.py` and `tests/tools` pass at `-n 1`, in a host gap on rpg-planner's slot. The `.out` files go with the S10.
- [ ] AC4: TCK-20260822 is in tickets/done with a completion summary.
- [ ] AC5: the PR merges after #1068. If #1068 slips past about 2026-12-13, ship without item 1 and send item 1 in a follow-up before 2026-12-15.
- [ ] AC6: the PR body cites #1045 7441616188.

## Related Tickets
- TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (closed here)
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK
- TCK-20261117-THE-SLOW-CORPUS-GRADE-PINS-ARE-STALE-ON-MAIN

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/slow_known_reds.yaml`
- `tests/unit/tools/test_slow_regression_report.py`

## Assumptions / Open Questions
- The SOCIAL and ECONOMY values for UP123 are rpg-planner's local reads. The PR states them as reported.
- The owner approved the GF123 and FE42 re-anchors on ubuntu in #1045 7441616415, re-measured on a main that contains #1068. The order is #1063 → #1068 → this PR → the re-anchor. This PR keeps the GF123 and FE42 entries. When the re-anchor PR lands, it removes those two entries and their two rows in the item-5 pin test, in the same change, and testing-planner reviews it. If the re-anchor merges before this PR, items 2–3 are dropped from this PR. If the first slow run after #1068 shows FE42 green before the re-anchor, FE42's entry is retired then.

## Durable state, lifecycle and clocks
All four entries expire on 2026-12-31.

## Problem
Four deterministic reds are owned as flaky under a ticket that does not fix them, and they expire on 12-15.

## Approach
Re-own each one as broken under the ticket that re-anchors or fixes it, as the owner answered, and correct the pins.

## Revert Path
Revert the yaml and test diffs, and reopen TCK-20260822.

## Implementation Notes
Edited in place the four entries' kind, ticket, owner, expires_on and note (added_on kept); the notes cite #1045 7441616188. Test: the flaky-owner test and constant became `test_real_file_owns_each_four_corpus_guard_as_broken_under_its_real_owning_ticket` over `CORPUS_GUARDS_RE_OWNED_AS_BROKEN`; the 11-23 pin drops frontier_extended_seed42_200t_narrative with a UP42-form comment. Not pushed: the push waits for caravan #1068 on main (AC5).

## Test Summary
- tests/unit/tools/test_slow_regression_report.py at -n 1: 67 passed (/mnt/data2/rpg-measure/testing-four-corpus-reds-re-owned/report_tests.out).
- tests/tools at -n 1: 6603 passed, 1 failed (the REGISTRY no-drift test, expected before the close regenerated the registry), 57 skipped, 1 xfailed (tests_tools.out). The no-drift test is re-run after the close.

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (four entries)
- tests/unit/tools/test_slow_regression_report.py (items 5-6)
- this ticket and TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (closed), docs/REGISTRY.yaml, agent-monitoring shards

## Completion Summary
The four corpus grade reds filed as flaky on 2026-11-23 are owned as broken under the tickets that fix them, expiring 2026-12-31, per owner answers Q1-Q3 in #1045 7441616188. TCK-20260822 is closed (Q3). GF123 and FE42 stay until ubuntu's re-anchor merges; UP123's split is told to the planner if #1068 slips past about 12-13.
