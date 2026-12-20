---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-PR-RENDER-FILED-TICKETS-SECTION
phase: open
date: 2026-12-20
tags: [delivery, process-improvement]
---

# TCK-20261220-PR-RENDER-FILED-TICKETS-SECTION

## Title
PR body lists the tickets a branch files, with why and status, in a rendered "Filed tickets" section

## Status
OPEN

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Owner rule #1093 7887341564 (2026-12-20, asked by lead-planner-u24 after #1179): a PR that files new tickets (todos/ filings riding along) lists each filed ticket in its description with its id and one line on why it is filed (what found it or asked for it) and its status. One line naming the ids is not enough; the title stays as is. agent-working adds a "Filed tickets" section to the PR body template. Owner-directed, so outside the process freeze. Filed by agent-working-planner-u24; until it lands, planners fill the section by hand.

## Scope
1. `tools/delivery/pr_render.py`: discover the tickets this branch files = ticket files ADDED (not modified) under `agent-working/tickets/todos/` (any subfolder) versus the base ref (`git diff --name-only --diff-filter=A <base>...HEAD`), plus any ticket under `inprogress/` added by the branch. Discovery is independent of commit subjects. Reuse the existing run_command / base_ref seams.
2. New filler `filed_tickets` and template section `## Filed tickets` in `tools/delivery/templates/pr_body.md`, placed after `## Tickets`, written `{{filed_tickets?}}` style so the section drops when the branch files nothing.
3. One table row per filed ticket: id | title (`## Title`) | why (first sentence of `## Request Summary`, whitespace collapsed, capped like other table cells) | status (`## Status` value, plus the folder, e.g. `OPEN (todos/seat-communication)`). A missing field renders "(none recorded)".
4. `docs/guides/delivery_process.md` (PR Body Template / Review notes): one short paragraph naming the section, its source and that it renders only when the branch adds todos/ or inprogress/ tickets.

## Out of Scope
Changing Closes: logic (filed tickets stay out of Closes:, TCK-20261002-PR-RENDER-CLOSES-LISTS-FILED-FOLLOWUPS). pr_body_lint enforcement of the new section (report-only rule for now). A new ticket field for dispatch state (parked/dispatched): the planner adds that in the Request Summary when filing.

## Acceptance Criteria
1. A branch that adds two todos/ tickets (one in a subfolder) renders `## Filed tickets` with two rows carrying id, title, why and status as in Scope 3.
2. A branch that only modifies an existing todos/ ticket, or files nothing, renders no `## Filed tickets` section.
3. A ticket moved todos/ -> done/ by the branch is not listed as filed (it closes, and shows in `## Tickets`).
4. A filed ticket with no `## Request Summary` renders "(none recorded)" in the why cell, and the render does not fail.
5. Existing `tests/tools/test_delivery_pr_render.py` pass; new tests cover AC1-4 with the fake run_command; `pr_body_lint.py` passes a body rendered with the new section (existing lint tests pass).
6. ruff + mypy clean on the changed files.

## Related Tickets
TCK-20261002-PR-RENDER-CLOSES-LISTS-FILED-FOLLOWUPS, TCK-20260924-DELIVERY-PR-RENDERER

## Related Docs
docs/guides/delivery_process.md (PR Body Template, PR Lifecycle)

## Related Stored Artifacts
None.

## Related Code Areas
tools/delivery/pr_render.py, tools/delivery/templates/pr_body.md, tools/delivery/pr_body_lint.py, tests/tools/test_delivery_pr_render.py

## Assumptions / Open Questions
"Filed" = added by the branch under todos/ or inprogress/. A planner's local-only filing branch that later rides a PR renders correctly because the diff is against the base ref.

## Durable state, lifecycle and clocks
None: render-time read of ticket files; nothing stored.

## Problem
PR bodies with ride-along ticket filings name the ids at most; the owner cannot see why each was filed or whether it is parked or dispatched without opening each file.

## Approach
Diff-based discovery of added todos/inprogress ticket files, one optional table section filled from each ticket's Title, Request Summary and Status.

## Revert Path
Revert the commit; the template section and filler go away together, bodies render as before.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
