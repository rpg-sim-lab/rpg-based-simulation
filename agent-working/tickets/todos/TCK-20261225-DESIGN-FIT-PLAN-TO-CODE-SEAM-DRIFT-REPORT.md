---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT
phase: open
date: 2026-12-25
tags: [process-improvement]
---

# TCK-20261225-DESIGN-FIT-PLAN-TO-CODE-SEAM-DRIFT-REPORT

## Title
Report a new cross-package public function that the plan's seam list does not name

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 3; src 0; layers 0

## Request Summary
Split from scope 8 and AC7 of the parent ticket (planner ruling, 2026-12-25). Not a new process rule: the lead reads it as existing scope under owner decision #1093 7800994277. Lead finding 2026-12-17, the second owner catch on #1154: `selected_lead(state, entity, material: str)` appeared at code time and was not in the plan.

## Scope
1. A deterministic diff check: a new public function in `src/` that another package imports, and that the plan's seam list (functions or seams that code outside the module calls, with signatures) does not name, is flagged. The planner then reruns design-fit on the diff.
2. Report-only, and it stays so unless the owner rules otherwise.

## Out of Scope
- Blocking, any `src/` edit, the reviewer card.

## Acceptance Criteria
1. A fixture diff that adds an imported public function the seam list does not name (the #1154 `selected_lead` case) is flagged.
2. It is quiet when the list names the function.
3. The check never fails a job. Each of the three has a test.

## Related Tickets
- TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK (parent)

## Related Docs
- docs/guides/delivery_process.md ("Design-fit review")

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261217-DESIGN-FIT-TRIGGER-DETECTOR-AND-BLOCKING-PR-CHECK/

## Related Code Areas
- tools/gate_checks/

## Assumptions / Open Questions
- How a seam list is read by a script: the plans write it as prose or a table today.

## Durable state, lifecycle and clocks
N/A: tooling only; no simulation state.

## Problem
A seam added during implementation is never design-reviewed.

## Approach
Compare the diff's new imported functions with the plan's seam list and print the difference.

## Revert Path
Revert the PR.

## Implementation Notes
(to be filled by the implementer)

## Test Summary
(to be filled by the implementer)

## Files Changed
(to be filled by the implementer)

## Completion Summary
(to be filled by the implementer)
