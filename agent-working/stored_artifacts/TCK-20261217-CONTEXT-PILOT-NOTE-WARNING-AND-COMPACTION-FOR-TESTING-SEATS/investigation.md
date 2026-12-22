---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS
artifact_type: investigation
phase: done
date: 2026-12-22
tags: [process-improvement]
---

# Investigation: CONTEXT-PILOT

Labels: **D** documented (code.claude.com, read 2026-12-22), **O** observed on u24 (read-only), **I** inferred. Claude Code 2.1.355.

## Q1: does the window setting work per seat, also outside the launcher?

- D (env-vars, model-config): `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is a token count, at least 100000, capped at the model's window. It takes precedence over `/autocompact`, `--autocompact` and the `autoCompactWindow` setting.
- D (model-config, cli-reference): `--autocompact <auto|tokens>` sets it for one launch and overrides any settings scope (v2.1.221+). O: `claude --help` lists it.
- D: `autoCompactWindow` / `modelSettings.<model>.autoCompactWindow` are per settings file and per model, not per seat.
- I: a launcher flag or env reaches only seats started by `launch.py`. A seat started by hand gets neither; no per-seat route exists for it short of typing the flag. Not documented either way.
- **The window is not the trigger point.** D: the `auto` window on 1M models is 400K and compaction happens at about 367K. I: trigger is about window - 33k, so compaction at ~250k needs a window of ~283k. A window of 250k would compact near 217k, before the 225k warning.
- O: `~/.claude/settings.json` has `modelSettings` for `claude-opus-5-5` (800000) and `claude-sonnet-5-5` (600000) only (file modified 2026-12-22 15:22). Today's seats run `-5-6` models, which have no entry. The ticket's "800k / 600k" describes the 5-5 entries.
- O: transcripts under `~/.claude/projects/` hold 334 `compact_boundary` rows, all `auto`. Since 12-17 `preTokens` runs 203k to 352k, including testing seats. So auto-compaction already happens, below both configured and default windows.
- Cause (lead's study, #634 7801916927): the 48 auto-compactions from 12-13 to 12-17 all fired after about 54.5 minutes idle, just before the 1 h cache expiry, 41 of them at 200-283k.
- O: the 37 `compact_boundary` rows from 12-17 on fit it: every one follows the last assistant row by 45-65 minutes (median 54.7), `preTokens` 203k-352k. None looks window-triggered.
- So the window only matters for a busy seat, and the `PreCompact` hook also covers idle compactions. Whether the window setting changes idle compaction is not documented.

## Q2: what PreCompact gets, and exit 2

- D (hooks): stdin has `trigger` (`manual`/`auto`), `custom_instructions` (null on auto) and the common fields (`session_id`, `transcript_path`, `cwd` in the examples). Matchers `manual`, `auto`.
- D: on exit 0 without blocking, stdout becomes instructions for the compaction summary, under 10,000 characters. `systemMessage` is discarded, so the hook cannot show the seat a warning at that moment.
- D: exit 2 on a proactive auto-compaction skips it and the conversation continues uncompacted. If compaction was recovering from a context-limit error, the request fails. Growth past the window while blocked is otherwise not documented.
- I: exit 2 on an unattended seat means unbounded growth up to the model limit. The plan never blocks.
- D: PostCompact gets `compact_summary`; it has no decision control. SessionStart `source=compact` adds hook stdout / `additionalContext` to context.

## Q3: mid-ticket or at a boundary

- O: a `compact_boundary` row has a timestamp, `trigger`, `preTokens`, `postTokens`. A run record has `ticket_id`, `session_id`, `start_ts`, `end_ts`.
- I: compaction is mid-ticket when a ticket's window for that session contains its timestamp. `start_ts` of a hand closure is derived from tool activity, so the window starts at the dispatch message in the transcript when that is earlier. Tickets still open at report time have no run record: take dispatch and branch from the transcript by hand.

## Code read

- `context_size.context_warning()` (plan base `eddae97a9`, #1219 open): one line per crossing at `CONTEXT_THRESHOLD`, marker `<state>/context_over/<session>`, re-armed below the limit; rows via `resolve_write_target`. #1219 changes only `_append_row`.
- `seat_hook.py` (main): one entry point; `Stop` already has its own output shape, so a plain-stdout `PreCompact` branch fits.
- `seat_notes.note_flags()` checks the `Reconciled against:` line and superseded citations. It does not check an open-items block or note age against commits.
- `session_start_hook.py`: rereads note and rules on `compact`; `compact_reconcile_line` (from #1218) adds a line when the note is older than the rules page.
- `launch.build_command()` builds argv and `SESSION_ROLE`; one place to add a flag.
- `testing-implementer` has `max_sessions: 2`.
- Prior art: `search_docs` returned the reset-boundaries guide and the session-layer plan; nothing on PreCompact.
