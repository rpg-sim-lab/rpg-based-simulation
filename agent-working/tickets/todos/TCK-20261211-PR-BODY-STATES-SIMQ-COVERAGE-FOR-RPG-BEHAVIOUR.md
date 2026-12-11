---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261211-PR-BODY-STATES-SIMQ-COVERAGE-FOR-RPG-BEHAVIOUR
phase: open
date: 2026-12-11
tags: [delivery, process-improvement]
---

# TCK-20261211-PR-BODY-STATES-SIMQ-COVERAGE-FOR-RPG-BEHAVIOUR

## Title
The PR body carries a SimQ coverage line for RPG behaviour changes

## Status
OPEN

## Tier
hotfix

## Type
feature

## Priority
P1

## Request Summary
Owner decision #1093 7608097334 (2026-12-11), item 3: every PR that adds or changes RPG behaviour states which SimQ event or pillar covers it, or "none, on purpose, because …". The fresh-eyes reviewer checks it. rpg-planner applies the rule by hand until this lands, and passed the template and lint to agent-working (fyi, 2026-12-11). Filed by agent-working-planner-u24.

## Scope
1. `tools/delivery/templates/pr_body.md` gains a `## SimQ coverage` section after `## Behaviour change`. pr_render fills it as "n/a: no src/ change" when the branch diff has no `src/` path, and leaves it UNFILLED otherwise, so the author has to write it.
2. pr-body-lint fails a PR whose diff touches `src/` and whose SimQ coverage section is empty or still UNFILLED. Any written text passes, including "none, on purpose, because …".
3. delivery_process.md, "PR Lifecycle": one line stating the rule and citing #1093 7608097334.
4. Tests: the render fills n/a without src/ and UNFILLED with it; lint fails empty or UNFILLED with src/, passes written text, and passes a non-src PR.

## Out of Scope
- Judging whether the stated coverage is right. That's the fresh-eyes reviewer's job.
- The SimQ coverage audit and gap closing (items 1-2 of the decision; rpg-planner).

## Acceptance Criteria
1. Scope 4's tests pass, along with the existing pr_render and pr-body-lint tests.
2. A docs-only PR renders and lints exactly as before, apart from the n/a line.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY (#1094; same template and doc)

## Related Docs
- docs/guides/delivery_process.md ("PR Lifecycle")

## Related Stored Artifacts
None.

## Related Code Areas
- tools/delivery/templates/pr_body.md, tools/delivery/pr_render.py
- .github/workflows/pr-body-lint.yml and its script
- tests/tools/test_delivery_pr_render.py

## Assumptions / Open Questions
- "RPG behaviour" is approximated as "the diff touches `src/`". A src/ refactor with no behaviour change writes "none, on purpose, because no behaviour change".

## Durable state, lifecycle and clocks
N/A: delivery tooling only.

## Problem
The owner's SimQ coverage rule is enforced by hand only. A PR body has no place for it, and nothing flags a missing statement.

## Approach
Add a template section that pr_render fills as n/a for non-src PRs, and a lint check that requires text in it when the diff touches src/.

## Revert Path
Revert the PR. The rule stays in force by hand.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
