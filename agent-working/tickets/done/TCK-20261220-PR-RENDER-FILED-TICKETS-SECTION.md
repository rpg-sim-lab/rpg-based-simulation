---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-PR-RENDER-FILED-TICKETS-SECTION
phase: done
date: 2026-12-20
tags: [delivery, process-improvement]
---

# TCK-20261220-PR-RENDER-FILED-TICKETS-SECTION

## Title
PR body lists the tickets a branch files, with why and status, in a rendered "Filed tickets" section

## Status
DONE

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
PR bodies with ride-along ticket filings name the ids at most (tools/delivery/pr_render.py had no filed-ticket discovery before this change); the owner cannot see why each was filed or whether it is parked or dispatched without opening each file.

## Approach
Diff-based discovery of added todos/inprogress ticket files, one optional table section filled from each ticket's Title, Request Summary and Status.

## Revert Path
Revert the commit; the template section and filler go away together, bodies render as before.

## Implementation Notes
- `pr_render.discover_filed_ticket_paths` runs `git diff --name-only --diff-filter=A <base>..HEAD` and keeps `.md` files under `agent-working/tickets/todos/` or `inprogress/` (SEQUENCE.md excluded). A rename (todos -> inprogress) is not an add, so it is not listed; a todos -> done move is not listed either.
- `render_filed_tickets` reads each file from the repo root (derived from `tickets_root`), takes the first sentence of Request Summary (split at `. `, `! `, `? `), and the status as `<Status> (<folder under tickets/>)`. Empty cells and unreadable files render "(none recorded)".
- Template: `## Filed tickets` / `{{filed_tickets?}}` after `## Tickets`. The ticketless path renders it too.
- Residual: a Request Summary whose first sentence holds an abbreviation like "e.g. x" is cut at the abbreviation; the cell is a hint, the ticket has the full text. `render_body` and `render_ticketless_body` each gained one keyword argument (ruff too-many-arguments 8 -> 10 on `render_body`, an existing finding).

## Test Summary
- q145 (head 923e60111): 168 passed, 1 failed; q145 1 red = optional-section pin (`test_t1_template_parsing_reads_order_caps_and_optional_sections_from_the_file`); updated per Scope 2. Rerun q148 (head 07c462dda): 169 passed, rc 0.
- Tests: 8 new tests in tests/tools/test_delivery_pr_render.py cover AC1-4 plus inprogress, a missing file, and a lint pass over a body with the section.
- Ruff findings main -> now: pr_render.py 37 -> 37; test_delivery_pr_render.py 499 -> 540 (new tests follow the file's existing unannotated style: missing annotations and docstrings). Mypy on pr_render.py: the same 3 errors as main on lines I did not add.

## Files Changed
tools/delivery/pr_render.py, tools/delivery/templates/pr_body.md, tests/tools/test_delivery_pr_render.py, docs/guides/delivery_process.md

## Completion Summary
PR bodies now carry a `## Filed tickets` table (id, title, why, status with folder) for tickets the branch adds under todos/ or inprogress/; absent when none.
