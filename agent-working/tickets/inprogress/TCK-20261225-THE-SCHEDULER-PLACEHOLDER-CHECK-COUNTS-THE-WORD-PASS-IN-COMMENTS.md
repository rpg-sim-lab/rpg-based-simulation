---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SCHEDULER-PLACEHOLDER-CHECK-COUNTS-THE-WORD-PASS-IN-COMMENTS
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-SCHEDULER-PLACEHOLDER-CHECK-COUNTS-THE-WORD-PASS-IN-COMMENTS

## Title
The scheduler placeholder check counts the word "pass" in comments

## Status
INPROGRESS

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

## Test Summary

## Files Changed

## Completion Summary
