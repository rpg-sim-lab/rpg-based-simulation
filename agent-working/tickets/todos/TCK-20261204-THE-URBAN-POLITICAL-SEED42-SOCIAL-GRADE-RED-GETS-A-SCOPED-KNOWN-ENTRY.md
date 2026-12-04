---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-THE-URBAN-POLITICAL-SEED42-SOCIAL-GRADE-RED-GETS-A-SCOPED-KNOWN-ENTRY
phase: open
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-THE-URBAN-POLITICAL-SEED42-SOCIAL-GRADE-RED-GETS-A-SCOPED-KNOWN-ENTRY

## Title
The urban_political seed42 social grade red that the fight-XP landing causes gets an owner-approved scoped known entry

## Status
OPEN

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
- [ ] AC1: the entry is in the file with the fields above, and the file's own lint (`tests/unit/tools/test_slow_regression_report.py`) passes at `-n 1` on rpg-planner's host slot.
- [ ] AC2: the diff to `slow_known_reds.yaml` is this one entry only.
- [ ] AC3: the PR body cites #1045 7410894649 B5 (ii) and the proposed expiry.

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

## Test Summary

## Files Changed

## Completion Summary
