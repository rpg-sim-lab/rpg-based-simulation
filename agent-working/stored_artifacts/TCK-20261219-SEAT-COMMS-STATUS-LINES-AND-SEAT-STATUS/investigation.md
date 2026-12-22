---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS
artifact_type: investigation
phase: done
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Investigation: C2 status lines and seat_status

Evidence label: **inspected** (source and plan text read 12-20; nothing executed). Plan: epic plan 19902700f, C2 and section 2; schema from the roles review at e8b2722c5, section 1 (6.2).

## What exists
- State root: `<git-common-dir>/session-roles/` (`tools/sessions/state.py`: `state_root`, `_locked`, `_atomic_write`, `read_bindings`, `read_instance`). Per-role directories; `_`-prefixed entries are skipped by `guard.find_session_instance`, so `_status/` and `_runs/` do not look like roles.
- The one hook entry for per-seat checks is `tools/sessions/seat_hook.py`: checks are registered per `hook_event_name` (today UserPromptSubmit and PostToolUse run `context_warning`); a subagent call is silent; any error gives no output and exit 0 (fail-open).
- `.claude/settings.json` has no `Stop` entry. A Stop-time check therefore needs one new hook entry: a settings change, which belongs to the C5 owner bundle (the ticket says so). The check function itself can be registered in `seat_hook.py` now.
- The handover reconcile check already exists: `tools/sessions/seat_notes.py` `note_flags(note, page, root)` flags a seat note older than the rules page. `session_start_hook.py` lists `compact` in `SOURCES` and `REREAD_SOURCES`, so a compact start already rereads the note; it asks nothing about /clear today.
- Run records (`_runs/`) do not exist yet: they arrive with C1 (headless lifecycle). `needs_user` on a run record is therefore C1's field; C2 carries the owner flag on the status line (`kind: owner_flag`) and `seat_status` reads run records when present.
- The host queue ledger is C3's: `seat_status` reads a fixture-shaped ledger (the 14-column v5 line) until C3 merges; it does not import C3 code.

## Findings that shape the plan
1. The line schema is the roles review's, minus free text: `id, ticket_id, step, from, to, kind (status | question | finding | owner_flag), state, requires_action, summary, evidence, ts`. `owner_flag` replaces the `needs_user` mention in messages: only the lead turns it into an owner ask.
2. `state` reuses the C1 vocabulary (`ok | question | waiting_host | blocked | failed | stalled | died | done`) so one reader serves run records and lines.
3. fyi and ack stop being messages, so the unread count must be cheap and quiet: printed only when it changes (a cursor per reader holds the last count shown).
4. "Rewrite of cross_session_messages.md" is rule text. The planner's 12-20 order is draft only for the escalation table; I draft the whole change in `rule_text_draft.md` and edit no rule doc (owner bundle via the planner).

## Overlap check with C3 (planner asked)
C3 touches: `tools/sessions/host_queue/**`, `registries/host_queue.yaml`, `tests/tools/test_host_queue_*`. C2 touches: `tools/sessions/{status_lines,seat_status,stop_advisory,seat_hook,session_start_hook}.py` and `tests/tools/test_{status_lines,seat_status,stop_advisory,session_start_compact}.py`. Cards (`.claude/agents/**`, `docs/guidelines/session_roles/**`), `registries/session_roles.yaml` and any hook script other than `seat_hook.py`/`session_start_hook.py`: touched by neither. Disjoint.
