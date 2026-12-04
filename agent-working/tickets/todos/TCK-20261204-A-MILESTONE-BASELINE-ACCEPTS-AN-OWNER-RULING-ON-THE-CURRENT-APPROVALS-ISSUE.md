---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-A-MILESTONE-BASELINE-ACCEPTS-AN-OWNER-RULING-ON-THE-CURRENT-APPROVALS-ISSUE
phase: open
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-A-MILESTONE-BASELINE-ACCEPTS-AN-OWNER-RULING-ON-THE-CURRENT-APPROVALS-ISSUE

## Title
A milestone gate baseline accepts an owner ruling recorded on the current approvals issue (#1045), not only on #715

## Status
OPEN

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
- [ ] AC1: a `#1045 <id>` ruling passes `_lint_milestone_reference` and `rebaseline --milestone-reference` (test).
- [ ] AC2: `#715 <id>` still passes, and the existing v2 baselines still lint clean (test plus the existing corpus check).
- [ ] AC3: `#999 <id>` is refused, and the message names #715 and #1045 (test).
- [ ] AC4: rule 10 in baseline_change_policy.md names both issues and the 2026-12-01 move.
- [ ] AC5: `tests/unit/tools/test_rpg_gate_baseline.py` and `tests/unit/tools/test_rpg_gate_report.py` pass at `-n 1`, only on rpg-planner's host slot.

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

## Test Summary

## Files Changed

## Completion Summary
