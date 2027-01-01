---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Title
A status page of all seats, updated by their own hooks

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 9; src 0; layers 1

## Request Summary
Owner decisions rpg-private#2 8278999135 and 8279070251 (the second wins), handed over by agent-working-designer-u24. One private page shows
what needs the owner, what each seat does and what waits. A seat's line changes when its status changes: hooks, no timer, no model call, no
message from a seat.

## Scope
1. A hook notes a seat's status in a local file: working (a turn starts), idle or needs the owner (a turn ends), needs the owner (a permission
   prompt), closed (the session ends).
2. A detached writer puts the seats of its host on the page: one issue in the private repository that the host's setting file names, with one comment per
   host, edited in place, plus the same data as one JSON block. Each host writes only its own comment; each line names its host.
3. The page: needs you (questions and merges, oldest first), one line per seat, running workers, test queue, time of the update, and a plain
   line for each thing that could not be read.
4. `tools/sessions/stop_advisory.py` is removed: no settings entry starts it, and it forbids owner questions, which #1093 8177211410 allows.
5. The daily agent report says when the page could not be written.

## Out of Scope
- A timer or any polling.
- The artifact that shows the page (agent-working-designer-u24).
- Installing it on ubuntu: the same code, through its lead, after u24.
- The hook lines in `.claude/settings.json`: the planner adds them after the owner's yes.

## Acceptance Criteria
1. A question stays open until a record with `origin.kind == "human"` comes after it, or its PR is merged or closed. A peer message, a task
   notice, a scheduled prompt and a compaction summary do not close it. Tests cover each.
2. A permission prompt shows as "needs you" and goes away when the tool has run.
3. A subagent, a headless worker and a session outside the roster change nothing.
4. The hook prints nothing, always exits 0, makes no network call itself, and adds no measurable time to a turn end (measured before and after).
5. Changes within a few seconds become one write; an unchanged page is not written again.
6. Nothing is sent unless the target repository is private and is not the source repository. A line that looks like a secret is left out.
7. A working line says since when, so that a crashed seat is visible. Nothing that could not be read is shown as current.
8. After the install on u24desktop: a real question is on the page within a minute and is gone after the owner's answer.

## Related Tickets
- TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING (the private target and its checks)
- TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS

## Related Docs
- docs/guides/cross_session_messages.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS/

## Related Code Areas
- tools/sessions/seat_hook.py, seat_status.py, headless_runs.py, stop_advisory.py
- tools/agent-monitoring/daily_report_post.py

## Assumptions / Open Questions
Settled in plan.md.

## Durable state, lifecycle and clocks
N/A: no src change. One small local file per seat under the session state folder, replaced in place.

## Problem
N/A: new feature.

## Approach
See plan.md.

## Revert Path
Remove the hook lines; nothing else depends on the page.

## Implementation Notes
Built by one worker run (r20270101105648-31e497) in plan steps 1, 2, 4, 3, 5, 6, then reviewed by the planner; the differences from the
plan are in plan.md, "Changes made while building".

Found in the planner's trial with the real records of this host:
- The queue part listed every job that was stopped or cancelled, which made the page longer than one GitHub comment can be. It now leaves
  out every closed state the queue knows, and a page that would still be too long goes without the whole messages.
- Each seat's data also holds its whole last message, up to 2,000 characters.

Five hook entries in the project settings (owner: rpg-private#2 8279772456): `Stop`, `StopFailure`, `Interrupt` and `Notification` (only
permission prompts) run async; `SessionEnd` is waited for, because the session may be gone before an async hook has run.
`UserPromptSubmit` and `PostToolUse` ran `seat_hook.py` already.

## Test Summary
- `tests/tools/test_seat_board.py`, `test_seat_board_post.py` and a wiring test for the five entries, plus every test file that names a
  changed part. With the old queue rule the extended queue test fails.
- Dry trial on real records: one page with the two questions then open, six seats, two workers and the waiting test runs, in under a
  second; then one real write to the private page, read back with its data intact.
- Hook time, median of eight, before and after: tool call 92 and 94 ms, turn start 136 and 169 ms. The turn end's 132 ms run async.
  These calls did not come from a known seat; a seat's own record takes 3 to 26 ms more.

## Files Changed
- New: `tools/sessions/seat_board.py`, `tools/sessions/seat_board_post.py`, their two test files.
- Changed: `.claude/settings.json`, `tools/sessions/seat_hook.py`, `resolve.py`, `seat_notes.py`,
  `tools/agent-monitoring/daily_agent_report.py`, `daily_report_post.py`, `tests/tools/test_session_roster.py`,
  `test_daily_agent_report.py`, `test_settings_json_hooks_wiring.py`, `docs/guides/cross_session_messages.md`.
- Removed: `tools/sessions/stop_advisory.py`, `tests/tools/test_stop_advisory.py`.

## Completion Summary
Criteria 1 to 7 are met. Criterion 8 can only be seen after the merge, when the hooks run on the host: the planner checks it with the first
real question then and records the result in its next PR.

Added after the close, seen on 2027-01-01 once the hooks ran: criterion 8 is met. A merge question was on the page about 15 seconds after the
seat's message, and gone 39 seconds after the merge.

Known limit: a seat that crashes stays "working"; the line shows since when.
