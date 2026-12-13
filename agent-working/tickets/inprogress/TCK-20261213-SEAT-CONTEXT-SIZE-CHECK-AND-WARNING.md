---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
phase: open
date: 2026-12-13
tags: [agent-monitoring, hooks, process-improvement]
---

# TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING

## Title
A check reads each seat's real current context size and tells the seat and the lead when it is over 250k

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 5; src 0; layers 0

## Request Summary
Item 1 of the direction, the tooling half (the rule text is TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS). Order (agent-working-planner-u24): 1 SEAT-COST measurement, 2 CONTEXT-SIZE check, 3 CARDS, 4 MERGE-READINESS, 5 REGISTRY-RESYNC, then router part B.
Owner direction #1093 7665933516 (2026-12-13; threshold 250k per #1093 7665975124), relayed by lead-planner-u24. Survey by an Explore subagent on origin/main dc6ff05c2. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
1. A tracked CLI, `tools/sessions/context_size.py`, replaces the lead's untracked `.claude/handover/lead-planner-u24.context_count.py`.
   - Per seat (top-level transcripts only), it gives the current context as the newest transcript's last assistant message `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`. The lead's script also adds output tokens; this does not.
   - Flags: `--name`, `--limit` (default 250000), `--json`.
2. A hook entry point (same module) reads `transcript_path` from the hook payload and computes the same number.
   - At or over the limit it prints `additionalContext` to the seat: "context <n> >= 250k: reset at your next non-critical stop; take no new step or task before it".
   - It also appends one row per crossing to a monitoring shard (`context_over`), deduplicated per session. The lead's status view, or `context_size.py --over`, lists the seats that are over.
   - It fails open and stays fast: it reads the transcript tail only.
3. Wiring it into `.claude/settings.json` (event: UserPromptSubmit, plus PostToolUse throttled if needed) is an owner ask. Send the exact JSON via lead-planner-u24 before any edit to settings.json.

## Out of Scope
- The rule text in CLAUDE.md, the reset guide and the cards (the CARDS ticket).
- Resetting a seat automatically.

## Acceptance Criteria
1. On fixture transcripts the CLI gives the owner-formula number, and output tokens are not counted.
2. The hook below the limit prints nothing. At or over the limit it prints the additionalContext once per session and writes one shard row.
3. A malformed or missing transcript exits 0 with no output.
4. The lead can list the over-limit seats with one command.
5. The owner text for settings.json is in the ticket, and has been sent.
6. Run its tests, tests/tools for sessions and monitoring, ruff and mypy.

## Related Tickets
- TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS
- TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT
- TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (adjacent: handover cap; no threshold)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/ (README, schema.md)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/sessions/session_start_hook.py (hook output shape, L342)
- tools/agent-monitoring/context_search_hook.py (reads transcript_path, L65-90)
- tools/agent-monitoring/real_token_usage.py (L80-81)

## Assumptions / Open Questions
- Which hook event a peer-message wake fires (UserPromptSubmit or not): verify it in the plan before choosing the event.

## Durable state, lifecycle and clocks
N/A: agent tooling only; no simulation state.

## Problem
No tool tells a seat or the lead that a seat is over the context threshold, and the lead's ad hoc counter uses a different formula (it adds output tokens).

## Approach
A tracked CLI plus a hook entry point that reads the transcript tail; the settings wiring goes to the owner as text.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
