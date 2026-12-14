---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-SEAT-CONTEXT-SIZE-CHECK-AND-WARNING
artifact_type: investigation
tags: [agent-monitoring, hooks, process-improvement]
---

# Investigation

Read on origin/main f18814fbc (2026-12-13).

- **Formula.** `tools/agent-monitoring/real_token_usage.py` `RequestRecord.context_tokens` is input + cache write + cache read, without output. It is a property on a record; there is no free function to call on a `usage` dict.
- **Threshold.** `CONTEXT_THRESHOLD = 250_000` is in `token_report.py` on the #1118 branch only. It is **not on main yet**.
- **Lead's script.** `.claude/handover/lead-planner-u24.context_count.py` (untracked, main checkout) reads every transcript whole, adds output tokens, and keeps the newest transcript per `customTitle`/`agentName`.
- **Tail read.** In the largest transcript here (172 MB), the last 64 KiB hold 14 usage rows and 4 name rows. One large tool result can exceed 64 KiB, so the read must grow until it finds a usage row.
- **Seat of a session.** `tools/sessions/guard.py` `find_session_instance(state_root, session_id)` already maps a session id to its role instance.
- **Shard.** `tools/sessions/reset_boundary.py` `append_row` is the pattern: a bare weekly file written through `writer.write_line`.
- **Existing hooks.** `.claude/settings.json` has one `UserPromptSubmit` hook (`manual_actions.py`, prints nothing) and several `PostToolUse` hooks.

## Hook events (the ticket's open question)

From the official hooks reference, read by a docs agent; it covered about the first third of the page.

- `UserPromptSubmit` is documented as also firing "on turns Claude Code starts on its own". The visible text does **not** name peer messages or task notifications. No transcript on this host settles it: a hook that prints nothing leaves no record.
- `PostToolUse` supports `additionalContext`.
- `agent_id` is set when a hook fires inside a subagent. `agent_type` is also set for `--agent` sessions, so it cannot tell a subagent from a seat.
- Which `transcript_path` a subagent's hook receives is not stated.

Consequence: wire both events. A woken turn that calls any tool is then covered even if `UserPromptSubmit` does not fire. Not covered: a woken turn that only replies in text, and only if the event does not fire for it.

## Duplicates

TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY caps the handover note and has no threshold. No other tracked tool reports current context per seat.
