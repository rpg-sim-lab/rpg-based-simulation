---
status: historical
layer: guidelines
authority: P1
audience: agent
ticket_id: TCK-20261217-DELIVERY-PROCESS-TIER-TABLE-PHASE-COUNT
phase: done
date: 2026-12-17
tags: [documentation, process-improvement]
---

# TCK-20261217-DELIVERY-PROCESS-TIER-TABLE-PHASE-COUNT

## Title
The delivery-process tier table names the phases the pipeline actually runs

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R0

## Estimate
files 2; src 0; layers 0

## Request Summary
Docs only; rides the next agent-working-implementer-u24 PR.

agent-working-implementer-u24 found it while closing TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS (PR #1155): `docs/ai/system_overview.md` says standard is an 11-phase pipeline; `docs/guides/delivery_process.md` says "10-phase (+1 conditional: Security-Review)". The planner checked `.claude/workflows/implement-ticket.js` at main 3699fa408. Its phases are Scope, Investigate, Plan, Review, Implement, Document-Update, Architecture-Verify, Test, Parity, Security-Review (conditional), Verify and Finalize. That is 11 unconditional plus 1 conditional for standard. Investigate, Plan, Review and Architecture-Verify are skipped for hotfix. Document-Update runs on every tier (comment at "Phase 5a"). So system_overview.md is right, and delivery_process.md is wrong twice: the standard count, and the hotfix row, which leaves out Document-Update.

## Scope
1. In `docs/guides/delivery_process.md` "Tier Routing": hotfix = Scope → Implement → Document-Update → Test → Parity → Verify → Finalize; standard = full 11-phase pipeline (+1 conditional: Security-Review).
2. Grep docs/ and tools/ for "10-phase" and fix any other stale count found, or list it in the ticket if its owner is another seat.

## Out of Scope
CLAUDE.md: after #1155 it no longer carries phase counts and points to this guide. The pipeline itself. The `record_hand_orchestrated_closure.py` example event list.

## Acceptance Criteria
1. delivery_process.md's tier table matches implement-ticket.js's phase list per tier.
2. No "10-phase" count left in docs/ or tools/ text, or each remaining one is listed with its owner.
3. tests/docs passes (GitHub CI).

## Related Tickets
- TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS (#1155)

## Related Docs
- docs/guides/delivery_process.md
- docs/ai/system_overview.md
- docs/architecture/doc_updater_agent.md

## Related Stored Artifacts
None.

## Related Code Areas
- .claude/workflows/implement-ticket.js (read only)

## Assumptions / Open Questions
Wait for #1155 to merge before editing, so the guide and the new CLAUDE.md pointer land in order.

## Durable state, lifecycle and clocks
N/A: docs only.

## Problem
The delivery guide gives the wrong phase count for standard and leaves Document-Update out of hotfix, so seats reading it describe a pipeline that does not exist.

## Approach
Correct the table from implement-ticket.js's phase list; grep for other stale counts.

## Revert Path
Revert the doc commit.

## Implementation Notes
- Rides the TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY PR (ride-along (b)).
- Fixed the delivery guide's tier table and `docs/plans/agent_infrastructure/session_layer_working_process.md` (the other "10-phase").
- AC2, one remaining "10-phase": `docs/architecture/doc_topic_map.md` row C4 quotes CLAUDE.md's old wording. Owner of that file: ubuntu's agent-working seats; corrected row text is in the context ticket's Implementation Notes (ruling R3).

## Test Summary
Docs only; tests/docs runs on the PR CI (AC3).

## Files Changed
- docs/guides/delivery_process.md
- docs/plans/agent_infrastructure/session_layer_working_process.md

## Completion Summary
The tier table names the 11 phases and Document-Update for hotfix; the one other "10-phase" in docs/plans is fixed. The remaining one (doc_topic_map.md row C4) is listed above with its owner.
