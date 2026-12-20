---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS
phase: open
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Plan: C2 status lines, seat_status, Stop advisory, compact reconcile

## Files (9 + rule draft)
`tools/sessions/status_lines.py`, `seat_status.py`, `stop_advisory.py`; edits to `seat_hook.py` (register the Stop and UserPromptSubmit status checks) and `session_start_hook.py` (compact reconcile); tests `tests/tools/test_{status_lines,seat_status,stop_advisory,session_start_compact}.py`; `rule_text_draft.md` (staging, not applied). No settings, card, roster or doc rule edit.

## status_lines.py: the durable store
- **Location:** `<state root>/_status/<to>.jsonl`, one file per recipient role; cursors in `<state root>/_status/_cursors/<reader>.json` (last id read, last unread count printed). Outside the work tree, so never committed.
- **Record** (frozen dataclass `StatusLine`, JSON per line): `id` (`<ts>-<from>-<4 hex>`), `ticket_id`, `step`, `from`, `to`, `kind` in status|question|finding|owner_flag, `state` (C1 vocabulary), `requires_action` (bool), `summary` (<= 280 chars), `evidence` (list of path or sha strings), `ts` (UTC). A bad value raises `StatusError`; nothing is written.
- **Rules:** `owner_flag` is accepted only with `to` = a lead role (the lead alone turns it into an owner ask); `question` needs `requires_action: true`.
- **post:** under `state._locked` (flock), append one line; rotate when the file passes 1 MB (rename to `<to>.1.jsonl`, replacing the older generation).
- **read:** lines after the cursor id, searching `.1.jsonl` then the current file; a cursor id that rotated away returns everything (conservative). `read --peek` does not move the cursor; plain read moves it.
- **unread_count(role):** used by the hook; one cheap file read.
- **Lifecycle:** created on first post; closed lines never deleted by code; rotation keeps two generations (about 2 MB per recipient); the files are state-root runtime data like leases (inspection: `status_lines.py read`).
- **Subscriber:** a finished phase posts to a designer when its run record names one (C1 field); C2 provides the `post` call and a `to` list; wiring waits on C1 and is listed as open.

## seat_status.py (read-only, for the lead)
Three views from fixtures-or-real state: (1) seats x tickets (instance records + run records when `_runs/` exists, else instances only); (2) host queue state read from a v5-format ledger path given by `--queue` or `HOST_QUEUE_ROOT` (no C3 import; shows asked/approved/running/ended counts and the oldest waiting id); (3) unread lines per seat (counts from cursors, owner_flag lines listed first). `--json` for tests.

## stop_advisory.py
`stop_advisory(payload, roster, state_root)`: fires only for a long-lived seat that is not a lead, when the turn's last assistant text ends with a question to the user (last paragraph ends with `?` and addresses the user, not a quoted tool question); text from `payload["last_assistant_message"]` or the last assistant message of `transcript_path`. Fail-open (any error: silent). Output: one line telling it to raise an `owner_flag` status line to the lead instead of asking the owner. Per-ticket roles (C1 `lifetime`) are exempt; until the field exists an absent value reads as long_lived. Registered in `seat_hook.py` for event `Stop`; the settings.json `Stop` hook entry is a bundle item (C5), not made here.

## Unread status count
`seat_hook.py` also registers `unread_line` for UserPromptSubmit: prints "N unread status lines (python3 tools/sessions/status_lines.py read)" only when the count differs from the cursor's last printed count.

## Compact reconcile (D1 b)
`session_start_hook.py`, source `compact`: run `seat_notes.note_flags` for the seat's note; no flags: nothing added; flags: one line asking for a /clear and naming the flags. Pass and fail tests.

## Out of scope / open
`needs_user` on run records (C1 run-record field, C1 not built); designer-subscriber wiring (C1); settings Stop entry and cards (C5); rewriting cross_session_messages.md (draft only, owner bundle). Residual: a question detector is heuristic; a false negative is silent, a false positive is one advisory line.
