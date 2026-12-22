---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS
artifact_type: plan
phase: done
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Plan: C2 status lines, seat_status, Stop advisory, compact reconcile (Revision 2.1)

Revision 2 (12-20) folds testing-planner R1-R5, design-fit F1-F7 (`review_findings.md`) and owner #1093 7880739749 (the H4 escalation table is adopted, so C2 writes it into the guide). Revision 1 is in git history (7ce551758).

## Files (10 + rule draft)
`tools/sessions/status_lines.py`, `status_schema.py` (the state enum and legal pairs, F6), `seat_status.py`, `stop_advisory.py`; edits to `seat_hook.py` (Stop and UserPromptSubmit checks), `session_start_hook.py` (compact reconcile) and `docs/guides/cross_session_messages.md` (fyi/ack become status lines; `needs_user` becomes an `owner_flag` line; the H4 escalation table, adopted); tests `tests/tools/test_{status_lines,seat_status,stop_advisory,session_start_compact}.py`; `rule_text_draft.md` (staging; now only the wording source for the guide edit). No settings, card or roster edit.

## status_lines.py: the durable store
- **Location:** `<state root>/_status/<to>.jsonl`; one lock file `<to>.lock` beside it (F1: `path.with_suffix(".lock")` as `append_binding` does; append and rotate both run under that lock, never a lock on the .jsonl, which breaks on rename); cursors `<state root>/_status/_cursors/<reader>.json` written with `_atomic_write` (F4). Outside the work tree, never committed.
- **Record** (frozen dataclass `StatusLine`; field `from_role` serialised as `from`, F5): `v: 1` (reader skips and counts unknown versions, F5), `seq` (per-recipient monotonic integer assigned under the lock, R1/F4), `id` = `<seq>-<from>` (ts is display only), `ticket_id` and `step` optional (F6), `from`, `to` (both validated with `state._check_role`), `kind` in status|question|finding|owner_flag, `state` (from `status_schema`), `requires_action`, `summary` (<= 280), `evidence` (list of path or sha strings), `ts`. A bad value raises `StatusError`; nothing is written.
- **Legal (kind, state) pairs (F6):** defined once in `status_schema.py` with the state enum (the C1 run-record field imports it later, no second copy). `question` needs `requires_action: true`; `owner_flag` only to a lead role.
- **post:** under the lock: read the last complete line for the next seq; if the file ends in a fragment (no final newline) cut it back to the last newline first (F2); append one line with a single `os.write` on an `O_APPEND` fd; then rotate if over the limit (parameter, default 1 MB).
- **read:** takes no lock. Returns lines with `seq` > the cursor's `seq` (positional, never an id sort, F4). An unparseable LAST line is skipped and the cursor does not move past it (R2/F2); an unparseable earlier line is reported as corrupt, not dropped silently. `--peek` leaves the cursor; plain read moves it to the last returned seq.
- **Rotation without loss (F3/R3):** rotation drops only lines whose seq is at or below the minimum cursor of the known readers of that file; a line with `requires_action` or kind `owner_flag` that is still unread is carried into the new generation instead of deleted. When a read finds a seq gap anyway (reader never registered, cursor missing) it prints "N lines lost to rotation" from the gap size. Readers are known from the files in `_cursors/`; a recipient with no cursor file counts as cursor 0, so nothing is dropped before its first read.
- **unread_count(role):** cheap tail read: last seq in the file minus the cursor seq; no full parse.
- **Lifecycle:** created on first post; rotation as above; two generations kept; state-root runtime data like leases; inspection via `status_lines.py read --peek`.
- **Injected seams (R1):** `post(..., now=, root=)`, `read(role, reader, root, limit_bytes=)`; ids come from the lock-held seq, so tests need no id source, only a clock.
- **Subscriber:** a finished phase posts to a designer when its run record names one (C1 field); C2 supplies `post`; wiring waits on C1 (open item).

## Urgent path (H7, lead roles review 12-20)
- A line may carry `urgent` (bool). It is accepted only with a reason class `urgency` in: blocked_work | new_defect | data_loss_or_security | broken_shared_infra | real_deadline, and then it requires `severity` (high|critical), `expected_response` (<= 120 chars, e.g. "answer within the next stop"), and `fallback` (a role to take it if the recipient is unavailable, validated with `state._check_role`). A line missing any of these raises `StatusError`; nothing is written.
- Delivery (C1 fix): no CLI or API exists that a Python tool can call to wake a session (`SendMessage` is a model tool; the uds sockets in `from=` addresses are an unofficial protocol, not built on). So `post` of an urgent line writes the durable line first, then checks `state.read_instance(recipient)` with `state.liveness == live` (corrected at build: `find_session_instance` maps a session id to a seat, not a seat to its session; no instance record counts as not live): with a live session it prints `WAKE <recipient> now: <id> (<expected_response>)`, an instruction for the POSTING seat to send with SendMessage; with no live session it re-posts the line to the `fallback` role (`via_fallback: true`) and prints `WAKE <fallback> now: <id>`, and tells the poster. The wake therefore depends on the poster acting on the printed line; residual risk stated: a poster that ignores it leaves the recipient to find the line at its next prompt (the UserPromptSubmit unread line, urgent counted separately). The C1 spike result (f225f8f4c) is the place to look if a supported transport appears; the design then swaps only the print for a call.
- Carry bound (C3): lines carried through rotation (urgent, `owner_flag`, unread `requires_action`) count toward a hard cap of 200 per recipient. Past it nothing is dropped: `read` and `seat_status` print a warning "N carried lines over the cap" and rotation keeps carrying; the cap only controls the warning and a file-size note.
- Reader side: urgent lines list first in `read`, in the UserPromptSubmit unread line ("N unread, M urgent") and in `seat_status` (view 3), and they are exempt from rotation loss like `owner_flag` (F3).
- Fits H4: the escalation table gains a row `urgent (blocked, defect, data loss or security, broken shared infra, deadline)` handled by the named recipient at its next prompt, else the fallback role.
- Tests: each of the five classes accepted; missing severity, response or fallback rejected; the durable write precedes the printed WAKE line, which names recipient, id and expected response; with no live session the line is re-posted to the fallback role and the WAKE names the fallback; the cap warning appears past 200 carried lines and nothing is dropped; urgent sorts first; urgent survives rotation.
- Acceptance criterion added: an urgent line is durably written, the poster is told whom to wake (recipient, or fallback when none is live), and it is never silently dropped.

## Recipient and text checks (approved addition, planner review of 5b14a5014, 12-22)
- The store is local to the host. A recipient with no instance record under the state root is not on it: a non-urgent post raises `StatusError`, writes nothing and names SendMessage. An urgent post still goes to the fallback; a fallback with no instance record refuses the post. A known seat that is not live is accepted.
- Neither recipient nor fallback live: no `WAKE` line; the poster is told to message its host's lead seat.
- A newline in summary, step, expected_response, ticket_id or evidence is refused (one printed line per status line).
- An urgent owner_flag's fallback must be a lead too (the copy goes there).

## seat_status.py (read-only, for the lead)
Three views: (1) seats x tickets (instance records plus run records when `_runs/` exists); (2) host queue state from a v5 ledger given by `--queue` or `HOST_QUEUE_ROOT`: parsed by an explicit 14-column count, any other width prints "ledger format unrecognised" and exits 0 (F6); counts of asked/approved/running/ended and the oldest waiting id; (3) unread lines per seat, owner_flag first, using the same seq logic as `unread_count`. Read-only means: no lock, no cursor move, a torn last line tolerated. A missing queue path gives an empty view, exit 0. `--json` for tests. Fixtures are labelled "inspected" (copied from a v5 ledger header); N3: once C3 lands, a test compares the fixture header with the vendored `host_queue_common.sh` header.

## stop_advisory.py
- **Pure rule (R4):** `is_user_question(text) -> bool`. Take the last paragraph outside code fences and blockquotes, strip trailing whitespace and the characters `*`, `_`, `)`; true iff it ends with `?`. A question followed by a closing statement paragraph is silent.
- **Fire when:** the seat is long-lived and not a lead, and `is_user_question` holds for the last assistant text (`payload["last_assistant_message"]`, else the tail of `transcript_path`). Per-ticket roles (C1 `lifetime`) are exempt; an absent value reads as long_lived.
- **Fail-open (R5):** `stop_hook_active: true` is silent (no loop); unreadable roster, missing payload, unknown role (found via session id -> `find_session_instance`; unknown is silent) are silent; the transcript is read from its tail only (last ~256 KB); test with a ~50 MB fixture under a fixed time bound.
- **Output shape (F7), decided before code:** the Stop event does not take `hookSpecificOutput.additionalContext`. Output is `{"decision": "block", "reason": "<one line: raise an owner_flag status line to the lead instead of asking the owner>"}`, which the model sees and answers once; `stop_hook_active` stops a second block. Build step 1 re-reads the hooks reference (claude-code-guide) and the test asserts the exact JSON; if the doc says otherwise the plan is revised before code. `systemMessage` is rejected: it reaches the user, not the seat.
- Registered in `seat_hook.py` for `Stop`; the settings.json `Stop` entry is a bundle item (C5).

## Unread status count
`seat_hook.py` registers `unread_line` for UserPromptSubmit: prints "N unread status lines (python3 tools/sessions/status_lines.py read)" only when the count differs from the cursor's last printed count. Fail-open and cheap (tail read).

## Compact reconcile (D1 b)
`session_start_hook.py`, source `compact`: locate the seat note with `seat_notes(root, roster)` and `load_page(root)`; run `note_flags`; filter to the staleness flags only (a missing Reconciled line and superseded rules are other flags). Staleness flags: one line "reconcile your note (flags: ...)" (wording not "/clear"); none: nothing added. Missing note or any error: silent (fail-open). Tests: staleness flag fires; missing-Reconciled-line alone is silent (the chosen behaviour); no flags silent; raised error silent.

## Seam list (F7)
- `status_schema`: `STATES`, `LEGAL_PAIRS: dict[str, frozenset[str]]`, `check_pair(kind, state) -> None`.
- `status_lines`: `post(from_role, to, kind, state, summary, *, ticket_id=None, step=None, requires_action=False, evidence=(), urgent=False, urgency=None, severity=None, expected_response=None, fallback=None, root=None, now=None, limit_bytes=1_000_000) -> StatusLine`; `read(role, reader=None, *, peek=False, root=None) -> ReadResult(lines, lost, corrupt, skipped_unknown_version)`; `unread_count(role, root=None) -> int`.
- `stop_advisory`: `is_user_question(text) -> bool`; `stop_advisory(payload, roster, state_root) -> dict | None`.
- `seat_status`: `build_view(root, queue_path=None) -> dict`; `main(argv)`.
- `session_start_hook`: `compact_reconcile_line(payload, root) -> str | None`.

## Tests added by the reviews
R1 ids and clock; R2 half-written last line, post after a fragment; R3 posts crossing the limit in the 8x25 run, every seq readable or counted lost; F3 unread requires_action line survives rotation; R4 the table in `review_findings.md`; R5 fail-open cases and the 50 MB tail; F5 unknown `v` and `from_role` mapping and a bad role; F6 illegal pairs and the 14-column ledger parse plus an unrecognised width; F7 exact Stop JSON and the compact cases. N2: the detector runs over a small labelled committed set and the false-positive and false-negative counts are asserted. N1 (host queue versus GitHub CI for tests/tools) is the planner's call; tests go through the host queue until it rules.

## Out of scope / open
`needs_user` on run records (C1); no new wake channel is built; designer-subscriber wiring (C1); settings Stop entry and cards (C5); the `--runs` escalation row in the guide is written as conditional on C1. Residual: the question detector is heuristic; a false negative is silent, a false positive is one blocked stop answered once.
