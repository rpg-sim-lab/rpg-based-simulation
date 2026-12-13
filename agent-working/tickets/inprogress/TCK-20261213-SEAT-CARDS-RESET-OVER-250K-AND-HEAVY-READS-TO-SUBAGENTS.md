---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS
phase: open
date: 2026-12-13
tags: [process-improvement]
---

# TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS

## Title
Seat cards and the reset guide say: over 250k, reset at the next non-critical stop and take nothing new; send heavy reads to subagents

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 0

## Request Summary
Items 1 (rule) and 2 (subagents) of the direction. The rule supersedes the 11-26 "no /clear on size alone" and "clear only when the batch is done and over" rules. Order (agent-working-planner-u24): 1 SEAT-COST measurement, 2 CONTEXT-SIZE check, 3 CARDS, 4 MERGE-READINESS, 5 REGISTRY-RESYNC, then router part B.
Owner direction #1093 7665933516 (2026-12-13; threshold 250k per #1093 7665975124), relayed by lead-planner-u24. Survey by an Explore subagent on origin/main dc6ff05c2. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
1. One line in each function card's `## Card` (docs/guidelines/session_roles/functions/{planner,implementer,designer}.md): "Over 250k context: reset at the next non-critical stop; take no new step or task until reset."
2. One line in each function card: "Send heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent; keep only its summary."
3. Regenerate `.claude/agents/session-*.md`.
4. The card budget is `CARD_BUDGET_TOKENS = 456` (tools/sessions/card.py L21). If the two lines don't fit, raise it by the smallest amount needed. Name this ticket as the reason and say which dropped text stays dropped (ceiling-raise rule).
5. Owner text, sent via lead-planner-u24 before any edit:
   - a threshold paragraph for docs/guides/agent_session_reset_boundaries.md;
   - a CLAUDE.md line next to "Before proposing `/clear`".
   Both say the same as items 1 and 2.

## Out of Scope
- The check and hook (TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING).

## Acceptance Criteria
1. Every generated session card holds both lines, and tests/tools/test_session_cards.py passes.
2. Any budget raise is noted with its reason.
3. The owner texts are in the ticket, and have been sent before the guide and CLAUDE.md are edited.

## Related Tickets
- TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/ (README, schema.md)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/sessions/card.py, tools/sessions/generate_agents.py
- docs/guidelines/session_roles/functions/*.md
- .claude/agents/session-*.md (generated)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: agent tooling only; no simulation state.

## Problem
Seats carry large contexts into new tasks, and do heavy reads in their main context.

## Approach
Two card lines for every seat, regenerated cards, and owner text for the guide and CLAUDE.md.

## Revert Path
Revert the PR.

## Implementation Notes
- Dispatched by agent-working-planner-u24 (owner go 2026-12-13 21:10 via the lead, logged on #1093): code and text only until a host slot.
- **Card budget raised from 456 to 503** (`CARD_BUDGET_TOKENS`), the smallest amount that fits: the two lines cost about 47 tokens on the worst card (503; no margin left), and 24 of 32 cards were over 456. Reason: this ticket. Still dropped from the cards: the designer-brief and cross-session-message text (2026-10-16 planner, 2026-10-18 designer). This is another raise of the same ceiling (400, 415, 440, 460, lowered to 456, now 503), and the largest step so far; the owner confirms it on the PR.
- `AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md`, `host_suffixed_twins.md`, `planner.md` (margin note) and `test_session_platform_domain.py` follow the new number.

### Owner text 1: `docs/guides/agent_session_reset_boundaries.md` (not applied)
New section, between "Universal blockers" and "Boundary map":

```markdown
## Over 250k context

A seat at 250k context or more (input + cache write + cache read of its last request) resets at its next non-critical
stop and takes no new step or task until it has reset. It does not wait for the batch to be done, and on a SOFT row it
writes the handover note and proposes `/clear`. The Universal blockers above still hold. Before reaching the limit, send
heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary.
```

### Owner text 2: `CLAUDE.md` (not applied)
New bullet in "After Work", directly after the "Before proposing `/clear`" bullet:

```markdown
- Over 250k context: reset at the next non-critical stop and take no new step or task until reset. Send heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary (`docs/guides/agent_session_reset_boundaries.md`, "Over 250k context").
```

## Test Summary

## Files Changed
- docs/guidelines/session_roles/functions/{planner,implementer,designer}.md, docs/guidelines/session_roles/host_suffixed_twins.md
- .claude/agents/session-*.md (32 generated)
- tools/sessions/card.py, tests/tools/test_session_platform_domain.py
- docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md

## Completion Summary
