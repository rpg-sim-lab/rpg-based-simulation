---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION
artifact_type: plan
phase: open
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# Plan: the note check runs again at the compaction

## Changes
1. `tools/sessions/seat_notes.py`
   - New helper `note_state(root, seat, role, transcript) -> (state, reasons)`: the check now inside `precompact_text` (`precompact_state` with `load_page` and `last_activity`). It returns `("unknown", [])` on any exception. `precompact_text` uses it.
   - New `compacted_note_line(payload, root, seat, role) -> str | None` for a listed seat: runs `note_state`, writes the row, and returns the line for `stale` or `missing`, else None.
   - `DISPATCH_TAIL_BYTES` from 2 MiB to 8 MiB, so the second check does not lose a dispatch the first one saw. A dispatch more than 8 MiB back (about four compactions) can still be lost; that stays a documented limit.
2. `tools/sessions/session_start_hook.py`, `compact_reconcile_line`: after the role resolves, a seat in `COMPACTION_PILOT_SEATS` takes `compacted_note_line`; every other seat keeps today's code and text. One line either way.
   Text: `seat-notes: your note was <state> at the compaction (<reasons>): update it before any other step.`
3. `tools/agent-monitoring/context_pilot_report.py`: the row count also groups by `check`, and the text shows it.
4. Docs: `schema.md` (`precompact`: the field, two rows per compaction, the measured gap), `docs/guides/agent_session_reset_boundaries.md` and the README sentence on the note check.

## The record
- A field on the `precompact` kind: `check: "after"` on the second row. The first row gets `check: "before"`; a row without the field is an older `before` row.
- The after-row has `session_id`, `seat`, `state`, `reasons`, `check`. It has no `trigger`, which SessionStart does not pass.
- Pairing: same `session_id`, the newest `before` row earlier than the `after` row. A manual `/compact` has no `before` row.
- It is written by `append_row("precompact", ...)`, the same writer as the first row, and `precompact` is in the store's `MOVED_KINDS`, so it goes to the host store. No reason was found for a new kind, which would need the store, week-close and sweep lists changed.

## The planner's questions
- Dispatches before the compaction: seen when made in the gap (no miss in 92 compactions); older ones can fall outside 2 MiB, hence 8 MiB.
- Idle seat: the checks run about half a minute apart on the same inputs and agree. Both rows are written; the line is printed if the note is stale.
- Error: `note_state` turns an error into `unknown`, which is recorded and prints nothing. `compact_reconcile_line` keeps its outer catch for everything else, and the card is composed before it runs.
- Cost: about 25 ms more on a role hook with a 472 ms median.

## Not changed
`.claude/settings.json`, CLAUDE.md, the seat list, the window, the 225k/250k/275k limits, `PreCompact` wiring, the output for seats outside the list.

## Decision for the planner
The tail size (change 1, last point) is not in the ticket's scope list. Without it the ticket's criteria still pass, but the before/after comparison can show a false `stale` to `current`.

## Acceptance criteria
| Criterion | Change | Test |
|---|---|---|
| 1 activity after `PreCompact` is named | 1, 2 | test plan 1, 2 |
| 2 current twice prints nothing | 1 | 3 |
| 3 other seats and starts unchanged | 2 | 5, 6 |
| 4 an error never costs the card | 1, 2 | 7, 8 |
| 5 record described | 4 | review |

## Revert
Revert the commit. Rows with `check` stay readable: older code ignores the field.
