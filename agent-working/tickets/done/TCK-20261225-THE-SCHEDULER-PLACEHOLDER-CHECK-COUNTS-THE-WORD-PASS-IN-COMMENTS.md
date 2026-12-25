---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SCHEDULER-PLACEHOLDER-CHECK-COUNTS-THE-WORD-PASS-IN-COMMENTS
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-SCHEDULER-PLACEHOLDER-CHECK-COUNTS-THE-WORD-PASS-IN-COMMENTS

## Title
The scheduler placeholder check counts the word "pass" in comments

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Found by lead-planner-u24 on 2026-12-25 while reading PR #1333, whose CI went red because a new scheduler comment held the word "pass".

## Scope
tests/integration/kernel/test_milestone_a_closure.py looks for `pass` statements in the scheduler (by syntax tree), not for lines that contain the word.

## Out of Scope
The number of placeholders the check allows.

## Acceptance Criteria
1. A comment or a name that contains "pass" does not change the count.
2. A control proves that a new `pass` statement still turns the check red.

## Related Tickets
- TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/integration/kernel/test_milestone_a_closure.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A comment can turn the check red, so authors reword comments to please it.

## Approach
Count syntax nodes instead of text lines.

## Revert Path
Revert the PR.

## Implementation Notes
`_count_pass_statements` counts `ast.Pass` nodes; a control test shows that the word in a comment, string or name counts 0 and a new statement counts 1. The allowed count stays 0.

## Test Summary
Host job q700 on a9f6bcf48ab0b791e87fdd2107ed470507aba82a (run_todo_closes_tests.v1.sh): 239 passed, 64 skipped, rc=0.

## Files Changed
- tests/integration/kernel/test_milestone_a_closure.py

## Completion Summary
The scheduler placeholder check counts `pass` statements from the syntax tree, so a comment holding the word no longer turns it red.
