---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-THE-URBAN-POLITICAL-SEED42-SOCIAL-GRADE-RED-GETS-A-SCOPED-KNOWN-ENTRY
phase: done
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-THE-URBAN-POLITICAL-SEED42-SOCIAL-GRADE-RED-GETS-A-SCOPED-KNOWN-ENTRY

## Title
The urban_political seed42 social grade red that the fight-XP landing causes gets an owner-approved scoped known entry

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Request Summary
Owner answer #1045 7410894649, item B5 (ii): `tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed42_1000t_social_grade_stability` becomes a scoped known red with an expiry, owned by TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED. The answer covers no other edit.

The fight-XP landing (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL, values 40/8/1.5) moves the test's SOCIAL score against its anchor of 51.887:
- on main: 42.108, inside the ±20% window by 0.6;
- on the branch: 31.599, which is −39%.

Both runs were executed under S9 #1045 7409916686 and 7410034753; main passes alone and the branch fails alone. More contracts are accepted and completed, but the mechanism is not traced. The owning ticket's first step is a per-rule score breakdown.

## Scope
1. Append one entry to `tools/test_architecture/slow_known_reds.yaml`. It comes after every existing entry; no catch-all follows it, and none of the existing patterns shadows it:
   - `match`: the exact test id above;
   - `ticket`: TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED;
   - `owner`: rpg-planner;
   - `added_on`: the commit date;
   - `expires_on`: "2026-12-31", the proposed date, stated in the S10;
   - `kind`: broken;
   - `note`: the owner answer, the main, branch and anchor values, the two S9 ids, and that the first step is the score breakdown.
2. Until the fight-XP PR merges, the test still passes on main, so the report lists this entry as a stale mapping. That is expected and is stated in the PR.

## Out of Scope
- Every other known_reds entry, including the four EXIT-CODE-2 entries, which wait for rpg-planner's per-test ruling.
- The fight-XP change itself, and the score breakdown.

## Acceptance Criteria
- [x] AC1: the entry is in the file with the fields above, and the file's own lint (`tests/unit/tools/test_slow_regression_report.py`) passes at `-n 1` on rpg-planner's host slot.
- [x] AC2: the diff to `slow_known_reds.yaml` is this one entry only.
- [ ] AC3 (the PR body, written at PR time; checked by testing-planner before push): the PR body cites #1045 7410894649 B5 (ii) and the proposed expiry.

## Related Tickets
- TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED (owner of the red)
- TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL (the change that moves the score)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/slow_known_reds.yaml`

## Assumptions / Open Questions
- The expiry of 2026-12-31 is a proposal; the owner can change it.

## Durable state, lifecycle and clocks
The entry expires on 2026-12-31. Past that date the red reads EXPIRED and the slow report turns red, which forces a decision.

## Problem
An approved, expected red from the fight-XP landing would otherwise read UNOWNED in the slow lane.

## Approach
One owner-approved scoped entry with an expiry, owned by the ticket that traces the cause.

## Revert Path
Delete the entry.

## Implementation Notes
- Appended one entry at the end of `tools/test_architecture/slow_known_reds.yaml` (no catch-all exists, so nothing shadows it): match the UP42 1000t SOCIAL guard, ticket TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED, owner rpg-planner, added 2026-12-04, expires 2026-12-31 (a proposal), kind broken, note citing #1045 7410894649 B5 (ii), SOCIAL main 42.108 / fight-XP branch 31.599 / anchor 51.887, S9 #1045 7409916686 and 7410034753, cause not traced, first step a per-rule score breakdown. No other line of the file changed.
- Gate stop, then owner-approved exemption: the first run of `test_slow_regression_report.py` (70 passed, 1 failed) failed `test_real_file_has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor[urban_political_seed42_1000t_social]`, which pins (#715 7090968271) that 5 re-anchored corpus anchors have no owner or a flaky one. Stopped and reported, no edit. Owner answer #1045 7411265419, "(A) Exempt this one": only `urban_political_seed42_1000t_social` is removed from that parametrize list, with a comment citing 7410894649 and 7411265419; the other 4 anchors and the assertion are unchanged. Any further exemption (e.g. FE42) is its own owner ask.

## Test Summary
- 2026-12-04, first run on rpg-planner's HOST FREE, `-n 1`, entry only: `pytest tests/unit/tools/test_slow_regression_report.py -n 1 -q` -> 70 passed, 1 failed (the re-anchor pin, see Implementation Notes); stopped and reported.
- 2026-12-04, after the owner's exemption (#1045 7411265419), on rpg-planner's HOST FREE, `-n 1`: same command -> 70 passed in 1.70 s, rc 0. The pin's case count dropped by one (UP42 removed) and the file lint (`test_the_real_known_reds_file_is_loadable_and_lints_clean`) passes with the new entry (AC1). `git diff origin/main -- tools/test_architecture/slow_known_reds.yaml` is the one appended entry (AC2).

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (one appended entry, +7)
- tests/unit/tools/test_slow_regression_report.py (UP42 removed from one parametrize list, with the citing comment; +2/-1)

## Completion Summary
The UP42 1000t SOCIAL guard red is owned `kind: broken` by rpg-planner under TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED until 2026-12-31 (owner #1045 7410894649 B5 (ii)), and only that anchor is exempted from the re-anchor pin (owner #1045 7411265419). 70 passed at `-n 1`. AC3 is the PR body's citation.
