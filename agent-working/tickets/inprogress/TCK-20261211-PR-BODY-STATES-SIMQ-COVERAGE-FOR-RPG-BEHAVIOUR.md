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
INPROGRESS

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
4. delivery_process.md "CI Failure Triage" item 2, the bullet "Predict GitHub's mergeability with a driverless merge": the wording describes only the empty driver. On main 5ac6f088c, `tools/delivery/merge_ready.py` checks with `merge.registry-regen.driver=git merge-file %A %O %B` (the 12-14 ruling), while `tools/delivery/verify_record.py` and `resync_main.sh` still use the empty driver. Reword the bullet so it states what each tool runs on main at build time. Change the wording only; if verify_record should move to merge-file, that is a separate ticket (fyi from agent-working-planner-u24 via the leads, 2026-12-16).
5. Tests: the render fills n/a without src/ and UNFILLED with it; lint fails empty or UNFILLED with src/, passes written text, and passes a non-src PR.

## Out of Scope
- Judging whether the stated coverage is right. That's the fresh-eyes reviewer's job.
- The SimQ coverage audit and gap closing (items 1-2 of the decision; rpg-planner).

## Acceptance Criteria
1. Scope 5's tests pass, along with the existing pr_render and pr-body-lint tests.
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
Handed to ubuntu agent-working seats under #1093 7737740832 (#634 7764543925; origin/aw-tickets-for-ubuntu cc0b6481b). Dispatched by agent-working-planner to agent-working-implementer on 2026-12-16. Host constraint: code and plans only until the ONE re-anchor run seals (~18:30 +07); no pytest or mypy before then. Reviewer: agent-working-planner-u24, by PR comment, via the leads.
Item 4 wording source: agent-working-planner-u24 via the leads, 2026-12-16, written against main after #1145 (verify_record moves to the merge-file text merge; resync_main.sh keeps the empty driver on purpose, #1129).
Design: `## SimQ coverage` is a non-per-ticket filler `simq_coverage`. `pr_render --check` skips the section when the render left the placeholder (hand-written), compares it when the render wrote `n/a`. The lint reads the PR's changed-file list (CI step `gh api .../pulls/N/files` into `PR_FILES_FILE`; workflow gains `pull-requests: read`): no `src/` path passes; a `src/` path and a template-shaped body fails when the section is absent, empty or placeholder-only; an unreadable list warns and passes (planner read, 2026-12-16); `.github/pull_request_template.md` carries the section too.

## Test Summary

## Files Changed

## Completion Summary
