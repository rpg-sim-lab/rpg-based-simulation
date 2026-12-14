---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS
phase: done
date: 2026-12-13
tags: [process-improvement]
---

# TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS

## Title
The reset guide and CLAUDE.md say: over 250k, reset at the next non-critical stop and take nothing new; send heavy reads to subagents

## Status
DONE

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
Re-scoped on the owner's answers of 2026-12-13 (#1093 7673971988): no card line and no card budget raise; the rule reaches seats through CLAUDE.md and the reset guide.
1. A new "Over 250k context" section in docs/guides/agent_session_reset_boundaries.md, between "Universal blockers" and "Boundary map" (owner text 1 plus one sentence: for this rule a local-only commit noted by branch and sha in the handover note is not a blocker).
2. A CLAUDE.md bullet after "Before proposing `/clear`" (owner text 2).

## Out of Scope
- The check and hook (TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING).

## Acceptance Criteria
1. The reset guide and CLAUDE.md hold the owner-approved texts word for word (#1093 7673971988).
2. No role card, `.claude/agents/` file or `tools/sessions/card.py` changes; `CARD_BUDGET_TOKENS` stays 456.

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
Owner-approved text in the reset guide and CLAUDE.md.

## Revert Path
Revert the PR.

## Implementation Notes
- Dispatched by agent-working-planner-u24 (owner go 2026-12-13 21:10 via the lead, logged on #1093): code and text only until a host slot.
- A first version (3363e6c5e) added two card lines and raised the budget to 503. The owner declined the raise (#1093 7673971988), so the branch puts every card, agent file, card.py and follow-the-number file back to `main`'s content.
- Texts applied as written at 3363e6c5e; the added sentence sits on its own line at the end of text 1's paragraph.

### Owner text 1: `docs/guides/agent_session_reset_boundaries.md` (applied)
New section, between "Universal blockers" and "Boundary map":

```markdown
## Over 250k context

A seat at 250k context or more (input + cache write + cache read of its last request) resets at its next non-critical
stop and takes no new step or task until it has reset. It does not wait for the batch to be done, and on a SOFT row it
writes the handover note and proposes `/clear`. The Universal blockers above still hold. Before reaching the limit, send
heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary.
For this rule, a local-only commit whose branch and sha are in the seat's handover note is not a blocker.
```

### Owner text 2: `CLAUDE.md` (applied)
New bullet in "After Work", directly after the "Before proposing `/clear`" bullet:

```markdown
- Over 250k context: reset at the next non-critical stop and take no new step or task until reset. Send heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary (`docs/guides/agent_session_reset_boundaries.md`, "Over 250k context").
```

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

- Static checks 2026-12-14 (no Python changed): frontmatter OK, `generate_registry.py --check` in sync, `mypy_gate` rc 0.
- pytest: GitHub CI green on #1119 at 36744dc9a: 20 success, 6 skipped (owner, #1093 7678196033). Not run on the host.

## Files Changed
- CLAUDE.md, docs/guides/agent_session_reset_boundaries.md

## Completion Summary

The over-250k rule is in CLAUDE.md and in a new section of the reset guide, word for word from the owner-approved text (#1093 7673971988), with the added sentence that a noted local-only commit is not a blocker. No card, agent file, test or budget change.
