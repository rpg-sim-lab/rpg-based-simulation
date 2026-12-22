---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE

## Title
PostToolUse advisories (disk headroom, close-week, seat-notes cap, note staleness) repeat on every tool call: print each once per session until its value changes

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
tools/sessions/disk_warning.py, the agent-monitoring close-week nag, tools/sessions/seat_notes.py cap/staleness lines and any other PostToolUse advisory in seat_hook.py / post_tool_hook.py: emit once per session id per distinct value (e.g. free GB rounded, shard count, note length band); re-emit when the value changes or a new session starts. Hard checks (guard.py, write_path_guard, background guard) are not touched. Add counters: emitted vs suppressed per advisory, written to the monitoring shards.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. Same value, same session: printed once. 2. Value change or new session id: printed again. 3. Sentinel from another session id never suppresses. 4. A blocking hook's behaviour is byte-identical (regression test). 5. Counters land in the week's monitoring shard: emitted plus suppressed counts, read from the emitted rows (planner ruling 2026-12-22). 6. Fail-open on any sentinel error (prints as today).

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/disk_warning.py, tools/sessions/seat_notes.py, tools/sessions/seat_hook.py, tools/agent-monitoring/post_tool_hook.py, tests/tools/

## Assumptions / Open Questions
Sentinel location: the existing session state root used by seat_hook (no new root).

## Durable state, lifecycle and clocks
Per-session sentinel files under the session state root; removed with the session's state; inspected by `cat`; tests cover reset/new session.

## Problem
This planner session got the disk, close-week and seat-notes lines 10+ times each in a few hours; each repeat is context with no new information.

## Approach
One small helper `emit_once(session_id, key, value)` shared by the advisories.

## Revert Path
Revert this ticket's PR. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes
- New `tools/sessions/advisory_once.py`: `emit_once(advisory, value, session_id, now=None, where=Locations())`. One JSON sentinel per session and advisory under `<git common dir>/session-roles/advisory_once/<session>.<advisory>.json` (outside the work tree, swept after 24h), replaced atomically; fails open (any sentinel error returns True). One file per advisory because `post_tool_hook.py` and `retro_nudge_hook.py` run at the same time and would overwrite a shared file.
- Planner ruling (2026-12-22): a suppressed call writes no row, only a counter in its sentinel; a printed advisory writes one row (`tool` = `advisory:<name>`, `status` = emitted, `advisory_value` = first 80 characters, `suppressed_since_last`) through `writer.write_line`/`resolve_write_target`. Values are compared by a hash of the whole text.
- Limits: calls suppressed after a session's last print are never written, so the counts are a floor; two parallel runs of one hook can lose one increment.
- Time per call of `retro_nudge_hook.py` (2026-12-22, u24, load 1.9 with q239 running, scratch copies of main's merge base and this branch with the real monitoring data, 158 MB; 10 sessions of 4 calls, interleaved): before, first call of a session median 96 ms, later calls 75 ms (n=30); after, every call 108 ms (first and later). The later calls now recount the runs and weeks to know whether the value changed: about +33 ms per tool call.
- `disk_warning.line_value()` gives whole free GB; `post_tool_hook.py` prints the disk line only when `emit_once("disk-headroom", GB)` says so. `mid_session_line` is unchanged.
- `retro_nudge_hook.py`: seat-notes cap warning gated by `emit_once("seat-notes-cap", "<note>:<chars//500>")`; the retro nudge (`retro-nudge`, value = count) and close-week nag (`close-week`, value = message text) are gated per session by `emit_once` instead of the shared `.retro_nudge_state.json` (kept only as the no-session-id cooldown), which concurrent sessions in one worktree overwrote.
- `seat_notes.py` and `seat_hook.py` are unchanged: `cap_warning` is only called from the retro hook (and SessionStart, B2's), and `seat_hook`'s `context_warning` already fires once per crossing. The note-staleness lines are SessionStart-only.
- Existing test `test_a_note_over_the_cap_warns_on_every_write...` renamed and rewritten for once-per-band.

## Test Summary
`rpg_light.sh` on 2026-12-22, after origin/main was merged: `tests/tools/test_hook_advisories_once.py`, `test_retro_nudge_hook.py`, `test_disk_warning.py`, `test_post_tool_hook.py`, `test_subagent_stop_background_guard.py`: 65 passed. ruff: the new module and test file are clean; the other changed files have the same findings count as the merge base.
The one red reproduced before that was in this ticket's own sweep test: it set file mtimes from a different clock than the `now` it swept with (fixed in fd6b87cd2).
AC4: the diff touches no blocking hook (`guard.py`, `write_path_guard`, `subagent_stop_background_guard.py` unchanged), and the test runs the background guard three times with identical blocking output.
CI on #1217 then failed one test, `test_agent_working_paths_guard.py::test_no_live_code_names_a_moved_root`: the new test built its week folder from the hard-coded `"agent-working" / "agent-monitoring"`. It now uses `tools.agent_working_paths.AGENT_MONITORING`. Reran with `rpg_light.sh`: `test_agent_working_paths_guard.py`, `test_hook_advisories_once.py`.

## Files Changed
- tools/sessions/advisory_once.py (new)
- docs/agent-monitoring/README.md, docs/guides/agent_monitoring.md, docs/guides/agent_session_reset_boundaries.md
- tools/sessions/disk_warning.py
- tools/agent-monitoring/post_tool_hook.py
- tools/agent-monitoring/retro_nudge_hook.py
- tests/tools/test_hook_advisories_once.py (new)
- tests/tools/test_retro_nudge_hook.py
- agent-working/tickets/inprogress/TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE.md

## Completion Summary
The PostToolUse advisories print once per session until their value changes; prints are counted with the number suppressed before them. The cost is about +33 ms per tool call in the retro hook (Implementation Notes).
