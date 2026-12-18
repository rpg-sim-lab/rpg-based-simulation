---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-CLAUDE-MD-LEAD-MERGES-NO-GAME-CODE
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-CLAUDE-MD-LEAD-MERGES-NO-GAME-CODE

## Title
CLAUDE.md's merge row says the lead merges PRs that change no game code

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Owner decision #1093 7836193209 item 6 lets the lead merge PRs that change no game code. CLAUDE.md's Proactive Tool
Use table still says every merge is the user's. The owner approved the exact wording on #1093 7836579723.

## Scope
- `CLAUDE.md`, "Require explicit user opt-in" table, the row starting `` | `git push`, PR creation, `git checkout`/merge to land a batch | ``.
  At the end of its second cell (after `do not decide this yourself`, before the closing ` |`), add exactly:
  `; the lead merges PRs that change no game code (#1093 7836193209 item 6; docs/guides/delivery_process.md, "Who merges")`

## Out of Scope
Every other CLAUDE.md line. The REGISTRY Phase 2 CLAUDE.md lines are a separate owner ask.

## Acceptance Criteria
1. `git diff` of CLAUDE.md is exactly one changed line, adding only the approved clause.
2. It lands in the same PR as TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS (3c0c0b709) or a later one, never before it.
3. Any test that pins CLAUDE.md text still passes on CI; a pinned-text failure goes to the planner, never a test edit.

## Related Tickets
TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS

## Related Docs
CLAUDE.md, docs/guides/delivery_process.md ("Who merges")

## Related Stored Artifacts
None.

## Related Code Areas
None.

## Assumptions / Open Questions
None. The wording is owner-approved verbatim (#1093 7836579723 item 2).

## Durable state, lifecycle and clocks
None. This is doc text only.

## Problem
CLAUDE.md says every merge is the user's, but the owner now lets the lead merge PRs that change no game code.

## Approach
Add the one approved clause.

## Revert Path
Revert the commit.

## Implementation Notes
One clause appended to the second cell of the `git push`/PR creation/merge row, verbatim from #1093 7836579723 item 2 (verified by fetching the comment).

## Test Summary
Doc-only. `git diff CLAUDE.md` shows exactly 1 changed line; no test pins the row.

## Files Changed
CLAUDE.md

## Completion Summary
Done. Revert: revert the commit.
