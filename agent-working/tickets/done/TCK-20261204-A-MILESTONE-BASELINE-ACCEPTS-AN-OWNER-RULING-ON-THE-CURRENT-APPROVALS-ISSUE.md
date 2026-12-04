---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-A-MILESTONE-BASELINE-ACCEPTS-AN-OWNER-RULING-ON-THE-CURRENT-APPROVALS-ISSUE
phase: done
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-A-MILESTONE-BASELINE-ACCEPTS-AN-OWNER-RULING-ON-THE-CURRENT-APPROVALS-ISSUE

## Title
A milestone gate baseline accepts an owner ruling recorded on the current approvals issue (#1045), not only on #715

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Request Summary
`tools/test_architecture/rpg_gate_baseline.py` accepts a milestone owner-ruling ref only in the form `#715 <comment id>`:
- line 99: `MILESTONE_RULING_REF_RE = re.compile(r"#715 \d+")`;
- lines 443-468: `_milestone_ruling_problem` and `_lint_milestone_reference`;
- line 656: the `rebaseline --milestone-reference` refusal;
- line 754: the help text.

`docs/plans/test_architecture/reference/baseline_change_policy.md` rule 10 (line 78) says the same.

The owner approvals log moved from #715 to #1045 on 2026-12-01, because #715 reached GitHub's 2,500-comment cap. Ids on #715 stay valid. So any new milestone-reference ruling, for example the M1 (systemic_foundation) gate baseline, is a comment on #1045. The tool and the linter would refuse it.

Found by agent-working and verified by its owner. lead-planner-u24 relayed it to testing-planner on 2026-12-04.

## Scope
1. `rpg_gate_baseline.py`:
   - One named tuple of approvals issues, `APPROVAL_ISSUES = (715, 1045)`, documented as the owner approvals log in order of use.
   - The ref regex accepts `#<n> <comment id>` only for `n` in that tuple.
   - The refusal and lint messages and the `--owner-ruling-ref` help name both issues.
   - Recorded baselines that cite `#715 <id>` stay valid, so the v2 record is unchanged.
2. `baseline_change_policy.md` rule 10: "an owner-ruling comment on the owner approvals issue (#715 until 2026-12-01, #1045 after)", with the ref shape for both.
3. Tests in `tests/unit/tools/test_rpg_gate_baseline.py`:
   - `#1045 <id>` is accepted, by the linter and by `rebaseline --milestone-reference`;
   - `#715 <id>` is still accepted;
   - any other issue number, for example `#999 <id>`, is refused with the message naming both issues.

## Out of Scope
- Re-recording any baseline, and the M1 gate baseline itself.
- Other `#715` mentions outside this tool and rule 10. If the docs search finds another *validator* hard-coding #715, report it to its owner; don't fix it here.

## Acceptance Criteria
- [x] AC1: a `#1045 <id>` ruling passes `_lint_milestone_reference` and `rebaseline --milestone-reference` (test).
- [x] AC2: `#715 <id>` still passes, and the existing v2 baselines still lint clean (test plus the existing corpus check).
- [x] AC3: `#999 <id>` is refused, and the message names #715 and #1045 (test).
- [x] AC4: rule 10 in baseline_change_policy.md names both issues and the 2026-12-01 move.
- [x] AC5: `tests/unit/tools/test_rpg_gate_baseline.py` and `tests/unit/tools/test_rpg_gate_report.py` pass at `-n 1`, only on rpg-planner's host slot.

## Related Tickets
- TCK-20261116-RE-BASELINE-THE-RPG-GATE-REFERENCE-TO-A-MAIN-RUN-AFTER-M1-BASE

## Related Docs
- `docs/plans/test_architecture/reference/baseline_change_policy.md` (rule 10)

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/rpg_gate_baseline.py`
- `tests/unit/tools/test_rpg_gate_baseline.py`

## Assumptions / Open Questions
- A fixed tuple is preferred over "any issue": the check is that a ruling lives on the owner's log. If the log moves again, the tuple gains one entry.

## Durable state, lifecycle and clocks
None. A validator's accepted ref shape.

## Problem
New owner rulings live on #1045, but the milestone-baseline validator accepts only #715 refs, so it would refuse the next milestone reference.

## Approach
Accept refs on either approvals issue through one named tuple, and update rule 10 to match.

## Revert Path
Revert the regex, messages, doc line and tests. Existing #715 refs are unaffected either way.

## Implementation Notes
- `rpg_gate_baseline.py`: `APPROVAL_ISSUES = (715, 1045)` (commented: the owner approvals log in order of use, the 2026-12-01 move, ids on #715 stay valid). `MILESTONE_RULING_REF_RE` is built from it (`#(?:715|1045) \d+`, fullmatch as before, so `#10450 <id>` and `#104 <id>` are refused). The refusal (`_milestone_ruling_problem`), the lint message (`_lint_milestone_reference`), the missing-ruling refusal in `rebaseline` and the `--milestone-reference` help all name both issues. The recorded v2 baseline's `#715` ref is untouched and still matches.
- Docs: `baseline_change_policy.md` rule 10 names both issues, the 2026-12-01 move and both ref shapes; `rpg_gate_baseline_format.md` (the same rule restated for the flag) updated to match.
- Docs search (`--old-term "#715"`): the "required" hits (engine contracts, mechanics chapters, world_rules) cite past #715 rulings as sources, not the ref rule; unchanged. Grep of `tools/` and `src/` for another validator hard-coding #715 found none.
- The cherry-pick of 976a90ae5 conflicted on `testing-planner-parking.tools.jsonl` (not on main); it was left out of this branch (the planner's shard, its rows ride #1056).

## Test Summary
- 2026-12-04, on rpg-planner's HOST FREE slot, `-n 1`: `pytest tests/unit/tools/test_rpg_gate_baseline.py tests/unit/tools/test_rpg_gate_report.py -n 1 -q` -> 177 passed in 2.19 s, rc 0, at the head after merging origin/main db112911e. New: `test_the_approvals_issues_are_715_then_1045`; `test_a_ruling_on_either_approvals_issue_names_a_milestone_reference_and_lints_clean` [715, 1045] (AC1, AC2); `test_a_ruling_on_any_other_issue_is_refused_naming_both_approvals_issues` [#999, #10450, #104, bare #1045, #1045 abc] (AC3); `test_lint_refuses_a_recorded_ruling_on_another_issue_naming_both`; `test_cli_accepts_a_1045_ruling_and_its_help_names_both_issues` (AC1 via the CLI). The existing #715 tests and the v2 corpus lint pass unchanged (AC2).
- Review: testing-planner, code review of 90b702e69, OK, no blockers (read the rpg_gate_baseline.py diff and both doc edits).

## Files Changed
- tools/test_architecture/rpg_gate_baseline.py
- tests/unit/tools/test_rpg_gate_baseline.py (5 new tests, 10 cases)
- docs/plans/test_architecture/reference/baseline_change_policy.md (rule 10)
- docs/plans/test_architecture/reference/rpg_gate_baseline_format.md (the milestone-reference flag paragraph)

## Completion Summary
A milestone gate baseline now accepts an owner ruling recorded on either owner approvals issue, #715 (until 2026-12-01) or #1045, through one `APPROVAL_ISSUES` tuple; any other issue is refused with a message naming both. Recorded #715 refs stay valid. Rule 10 and the baseline format doc say the same. 177 passed at `-n 1`.
