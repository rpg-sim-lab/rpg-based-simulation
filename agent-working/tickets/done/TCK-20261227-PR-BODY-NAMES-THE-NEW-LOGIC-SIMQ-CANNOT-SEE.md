---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-PR-BODY-NAMES-THE-NEW-LOGIC-SIMQ-CANNOT-SEE
phase: done
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-PR-BODY-NAMES-THE-NEW-LOGIC-SIMQ-CANNOT-SEE

## Title
The SimQ section of a game PR names the new logic SimQ cannot see yet

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Owner decision #1093 8110827018 (2026-12-27): "None, on purpose" is no longer an answer. A game PR names the new logic SimQ cannot see yet, or says that it adds none. Added the same day by #1093 8111058491: new logic worth measuring gets its event in the same PR, and the section names that event first. Passed on by lead-planner-u24.

## Scope
The placeholder of the PR body renderer, the message of the PR body lint, GitHub's own PR template, the delivery guide; a warning on the old answer.

## Out of Scope
The one-time list of merged PRs (item 2 of the decision); SimQ itself; making the lint fail on the old answer.

## Acceptance Criteria
1. No place offers "none, on purpose" as an answer; all four ask first for the event the PR records, then for what SimQ still cannot see and whether it is worth measuring.
2. The lint reports the old answer as a warning and still passes, so no open PR starts to fail (test).

## Related Tickets
TCK-20261211-PR-BODY-STATES-SIMQ-COVERAGE-FOR-RPG-BEHAVIOUR

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/delivery/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
tools/delivery/pr_render.py:493 offered "none, on purpose, because ..." as a valid answer, so the template itself invited what the owner has ruled out.

## Approach
Same new question in all four places. The lint warns instead of failing because an open PR (#1449) still has the old sentence; failing can come later, once no open PR uses it.

## Revert Path
Revert the commit; the old wording returns and the warning goes.

## Implementation Notes
Written by the planner by hand. The lint looks for "none ... on purpose" only inside the SimQ section of a PR that touches src/, outside HTML comments.

## Test Summary
Light script, the tools and static test files that name the renderer, the lint or the template: 405 passed. Code health check OK.

## Files Changed
- `tools/delivery/pr_render.py`, `tools/delivery/pr_body_lint.py`
- `.github/pull_request_template.md`
- `docs/guides/delivery_process.md`
- `tests/tools/test_pr_body_lint.py`, `tests/tools/test_delivery_pr_render.py`

## Completion Summary
The template asks for the event a PR records and for what SimQ still cannot see, and the old answer is reported as a warning.
