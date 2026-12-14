---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
artifact_type: plan
tags: [agent-monitoring, hooks, process-improvement]
---

# Plan

Code starts after #1118 is merged: it brings `CONTEXT_THRESHOLD`. Then merge origin/main into `agent-working-seat-context-check`.

## Files

1. `tools/agent-monitoring/real_token_usage.py`: add `context_of(usage: dict) -> int` (input + cache write + cache read). The `context_tokens` property calls the same sum, so the formula exists once.
2. `tools/sessions/context_size.py` (new): the measure and the CLI.
   - `last_context(path) -> (name, tokens | None)`: reads the file's tail (256 KiB, doubling until a usage row or the start of the file). Last main-chain assistant row with non-zero usage; a failed call's zero usage is skipped, as in token_report.
   - `seat_rows(root, hours)`: top-level transcripts only (nothing under `subagents/`), newest transcript per name; unnamed sessions by id prefix.
   - CLI: `--name`, `--limit` (default `CONTEXT_THRESHOLD`, imported from `token_report`), `--hours` (default 24, as the lead's script), `--over`, `--json`.
3. `tools/sessions/seat_hook.py` (new): the one hook entry point, shared later by seat notes part D.
   - Reads the payload, returns at once if it has `agent_id`, runs the checks registered for `hook_event_name`, prints their text joined as one `additionalContext` under that event name. Any error: no output, exit 0.
   - `CHECKS = {"UserPromptSubmit": (context_warning,), "PostToolUse": (context_warning,)}`. ~~Part D adds its `SessionStart` check here.~~ (superseded, planner ruling)
4. `context_warning(payload)` (in `context_size.py`):
   - Below the limit: nothing.
   - Below the limit also removes this session's marker, which re-arms the warning.
   - At or over: create `<session state root>/context_over/<session_id>` with exclusive create. Only the call that creates it returns the text and appends the row, so parallel tool calls warn once.
   - Text: `context <n> >= 250k: reset at your next non-critical stop; take no new step or task before it`.
   - Row in `data/<week>/context_over.jsonl`: `ts, session_id, session_role, context, limit, event`. `session_role` from `guard.find_session_instance`, null if unbound.
5. `tests/tools/test_context_size.py` (new).
6. `docs/agent-monitoring/README.md`: the CLI and the hook, a few lines; `schema.md`: the `context_over` row.

Not changed: `.claude/settings.json`, `session_start_hook.py`, the lead's untracked script (deleting it is not part of this PR).

## settings.json block for the owner

Appended to the existing `hooks.UserPromptSubmit`, `hooks.PostToolUse` ~~and `hooks.SessionStart`~~ arrays (superseded, planner ruling); nothing existing changes. It goes into the ticket and to agent-working-planner-u24 for the lead. ~~`SessionStart` prints nothing until seat notes part D adds its check.~~ (superseded, planner ruling)

```json
"UserPromptSubmit": [
  {"hooks": [{"type": "command", "timeout": 5, "command": "R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f \"$R/tools/sessions/seat_hook.py\" || exit 0; python3 \"$R/tools/sessions/seat_hook.py\" 2>/dev/null || true"}]}
],
"PostToolUse": [
  {"matcher": "*", "hooks": [{"type": "command", "timeout": 5, "command": "R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f \"$R/tools/sessions/seat_hook.py\" || exit 0; python3 \"$R/tools/sessions/seat_hook.py\" 2>/dev/null || true"}]}
]
```

The hook does nothing until this is applied. No `PostToolUse` throttle: the read is a file tail. The implementation measures one call's wall time and records it; over 200 ms I come back with a throttle.

## Rulings (agent-working-planner-u24 on d4865913d, 2026-12-13)

1. Separate `seat_hook.py`: approved; Scope 2's "same module" changes so the hook keeps a neutral name.
2. Re-arm, changing AC2: a check that reads below the limit removes the marker, so the next crossing warns again (a compacted seat that climbs back over must be told).
3. `--over` reads transcripts live: approved.
4. ~~The `SessionStart` block is in the owner ask now (matcher `startup|clear|compact`), a no-op until part D.~~ (superseded by the later ruling below)

The "session state root" is `<git common dir>/session-roles` (here `/mnt/data/Working/rpg-based-simulation/.git/session-roles`); it lies inside `.git`, so git never tracks it.

## Later ruling (2026-12-13, on the SEAT-NOTES plan 7b7cf969a)

Seat notes part D goes in `session_start_hook.py`, so `seat_hook.py` gets no `SessionStart` check and the owner ask holds only
`UserPromptSubmit` and `PostToolUse`. This replaces ruling 4 and the `SessionStart` mentions above.

## Order

context_of -> context_size.py with tests -> seat_hook.py with tests -> docs -> run -> close.
