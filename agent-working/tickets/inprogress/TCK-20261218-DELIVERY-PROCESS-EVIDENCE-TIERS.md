---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS
phase: open
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS

## Title
delivery_process.md states the SMALL / BEHAVIOUR / DESIGN evidence tiers and who merges

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Owner decision #1093 7836193209 (2026-12-18, delivery speed-ups), item 1. The lead asked agent-working-planner-u24 to
write the evidence tiers into `docs/guides/delivery_process.md` as one section. The same section carries the items
that change what a PR needs before merge: item 2 (nightly SimQ), item 5 (fewer plan rounds) and item 6 (who merges).
Item 6 also makes the Short path's "The owner merges as before" wrong.

## Scope
- `docs/guides/delivery_process.md`: a new section "Evidence tiers: SMALL, BEHAVIOUR, DESIGN" after Delivery routes,
  with "Who merges". The Short path sentence points to it.

## Out of Scope
- `CLAUDE.md` (owner-only). Its Proactive Tool Use line, which says merges are the user's, is now narrower in practice.
  That goes to the lead as a finding.
- The standard kit, the nightly SimQ job and the REGISTRY untrack: their own tickets.

## Acceptance Criteria
1. The section states all three evidence tiers with their "use when" and "before merge" rules, matching item 1.
2. It states the who-merges rule and the game-code path list as item 6 lists them.
3. The lead has reviewed the text before close.

## Related Tickets
TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 (item 3).

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
None.

## Assumptions / Open Questions
None. The text follows the owner comment.

## Durable state, lifecycle and clocks
None. This is doc text only.

## Problem
Owner decision 7836193209 changed what evidence a PR needs and who merges no-game-code PRs. The delivery guide still
said the owner merges every PR and had no evidence tiers.

## Approach
One section with one table, written from the owner comment, plus a pointer from the Short path.

## Revert Path
Revert the commit. It is doc text only.

## Implementation Notes

## Test Summary

## Files Changed
- docs/guides/delivery_process.md

## Completion Summary
