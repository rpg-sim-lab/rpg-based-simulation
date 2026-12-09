---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-GOAL-CHOICE-TRACE-GUARDS-CHECK-PLAIN-IMPORTS-AND-ATTRIBUTES
phase: done
date: 2026-12-08
tags: [testing, observability]
---

# TCK-20261208-THE-GOAL-CHOICE-TRACE-GUARDS-CHECK-PLAIN-IMPORTS-AND-ATTRIBUTES

## Title
The goal-choice trace guards also catch plain `import` statements and attribute names

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Request Summary
`tests/architecture/test_goal_choice_trace_guards.py` landed with #1084 (merge a1b596a52, TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP). testing-planner OK'd it as is, with two optional follow-ups. rpg-planner handed them back as testing-planner's to file (12-07).

## Scope
1. `test_intelligence_imports_nothing_from_the_observability_package` also checks `ast.Import` nodes whose names start with `src.observability`, not only `ImportFrom`.
2. `test_record_builder_and_writer_use_no_clock_random_or_uuid` also checks `ast.Attribute.attr` against the same names (`rng`, `random`), not only `ast.Name` ids.

## Out of Scope
Any src change. The other three tests in the file.

## Acceptance Criteria
- [x] AC1: each widened check has an in-file negative case (a source snippet that the old check passes and the new one fails), proved by a parametrized test on a string.
- [x] AC2: the file passes on main at `-n 1`, run under the route scope.

## Related Tickets
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/architecture/test_goal_choice_trace_guards.py`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Two guards can be bypassed by `import src.observability…` or by `self.rng`.

## Approach
Widen the two AST walks.

## Revert Path
Revert the test change.

## Implementation Notes
- Both AST walks widened; each has a parametrized string case the old check passed.

## Test Summary
- AC2: the file passed at `-n 1` inside the route-scope run at b02cde900 (S9 #1045 7539044439; main merged into the branch).

## Files Changed
- `tests/architecture/test_goal_choice_trace_guards.py`

## Completion Summary
The two goal-choice trace guards now catch plain `import` statements and attribute names.
