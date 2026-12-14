---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
phase: done
date: 2026-12-13
tags: [agent-monitoring, hooks, process-improvement]
---

# TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING

## Title
A check reads each seat's real current context size and tells the seat and the lead when it is over 250k

## Status
DONE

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
2. The hook below the limit prints nothing. At or over the limit it prints the additionalContext and writes one shard row, then stays silent; a check that reads below the limit re-arms it, so the next crossing warns again. (Changed by agent-working-planner-u24 ruling on plan d4865913d, 2026-12-13: was "once per session".)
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
Rulings by agent-working-planner-u24 on plan d4865913d (2026-12-13):
- Scope 2's "same module" is changed: the hook entry point is `tools/sessions/seat_hook.py`, so it keeps a neutral name when seat notes part D shares it.
- Scope 2's "deduplicated per session" is changed with AC2: the warning re-arms when the context drops below the limit.
- The settings block holds only `UserPromptSubmit` and `PostToolUse`. An earlier version also carried a `SessionStart` entry for seat notes part D; that check goes in the already-wired `session_start_hook.py` instead (agent-working-planner-u24 ruling on the SEAT-NOTES plan 7b7cf969a, 2026-12-13).

Built 2026-12-13 (agent-working-implementer-u24):
- One `PostToolUse` call, timed five times as the settings command (`/bin/sh -c`, `python3` = /usr/bin/python3 3.12, on a real transcript): 87 to 125 ms. Under the 200 ms line, so no throttle. The existing hooks use `python3` too.
- Addition outside the plan, accepted by agent-working-planner-u24 (2026-12-13, on fd5fc1870): `context_over` is added to `week_close.py::MAIN_CHECKOUT_APPEND_ONLY_KINDS`. A seat in the main checkout writes the bare weekly file, which no PR carries.
- Which event a peer-message wake fires was not needed: the hook runs on `PostToolUse` as well as `UserPromptSubmit`.

Owner ask for `.claude/settings.json` (not applied by this PR; appended to the existing arrays):

```json
"UserPromptSubmit": [
  {"hooks": [{"type": "command", "timeout": 5, "command": "R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f \"$R/tools/sessions/seat_hook.py\" || exit 0; python3 \"$R/tools/sessions/seat_hook.py\" 2>/dev/null || true"}]}
],
"PostToolUse": [
  {"matcher": "*", "hooks": [{"type": "command", "timeout": 5, "command": "R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f \"$R/tools/sessions/seat_hook.py\" || exit 0; python3 \"$R/tools/sessions/seat_hook.py\" 2>/dev/null || true"}]}
]
```

## Test Summary

- Static checks 2026-12-14: ruff clean on the new tool files (test file has 36 style findings, outside the src-only gate); frontmatter OK, `generate_registry.py --check` in sync, `mypy_gate` rc 0.
- Live: hook wall time 87-125 ms over five calls, rc 0; `context_size.py` listed the live seats.
- pytest: GitHub CI green on #1120 at 7455047b4: 22 success, 5 skipped; the review follow-ups get their own run on #1120 before it is marked ready. (owner, #1093 7678196033). Not run on the host.
- Known gap: the hooks are not wired; `.claude/settings.json` takes the ticket's settings block from the owner.

## Files Changed
- tools/sessions/context_size.py (new), tools/sessions/seat_hook.py (new)
- tools/agent-monitoring/real_token_usage.py (`context_of`), tools/agent-monitoring/week_close.py (swept kind)
- tests/tools/test_context_size.py (new)
- docs/agent-monitoring/README.md, docs/agent-monitoring/schema.md

## Completion Summary

`tools/sessions/context_size.py` reads each seat's last request size and lists seats over 250k. `tools/sessions/seat_hook.py` warns a seat once per crossing and records a `context_over` row. Planner review of 7455047b4 had no blockers; its should-fix (check import inside the fail-open path, with a test), the plan's stale `SessionStart` lines and a slash-in-session-id test are folded in.

Known gap: the hooks do nothing until the owner adds the settings block above to `.claude/settings.json`.
