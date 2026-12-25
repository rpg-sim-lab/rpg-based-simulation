---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION

## Title
The note check before a compaction runs up to 34 minutes early, so it can call an out-of-date note current

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Owner #1093 7982978801 item 2 approved this hook change ("Yes, as a follow-up"): its own small ticket, after the process epic's main pieces, through a reviewed PR. The compaction pilot report found that the PreCompact hook runs when the summary is precomputed (about 220k context), 5 to 34 minutes before the compaction happens.

## Scope
1. After a compaction (SessionStart, `source: compact`), a pilot seat's note is checked again with the full `precompact_state` check: missing note, no NOW item, older than the rules page, older than the seat's last commit or dispatch.
2. When the note is stale or missing at that point, SessionStart prints one line that names the reasons and says to update the note before any other step.
3. That second result is recorded, so a report can compare it with the earlier `precompact` row.
4. Added 2026-12-25 on agent-working-planner-u24's plan review: the part of the transcript searched for a dispatch (`DISPATCH_TAIL_BYTES`) goes from 2 to 8 MiB, so the second check does not lose a dispatch the first one saw.

## Out of Scope
Blocking a compaction; any change to the 283k window or to which seats have it (another seat needs its own owner ask); comparing summary text with the note.

## Acceptance Criteria
1. A test: the note is current at PreCompact, the seat then commits or dispatches, and SessionStart after the compaction names the note as older than that activity.
2. A note that is current at both times prints nothing.
3. A seat outside `COMPACTION_PILOT_SEATS`, and a start that is not a compaction, print nothing new.
4. An error in the check never costs the role card.
5. The new record is described in docs/agent-monitoring/schema.md.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT (found it), TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK.

## Related Docs
docs/agent-monitoring/schema.md (`precompact`), docs/guidelines/session_roles/handover_notes.md

## Related Stored Artifacts
The pilot report, stored with TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT.

## Related Code Areas
tools/sessions/seat_notes.py (`precompact_state`, `last_activity`), tools/sessions/session_start_hook.py (`compact_reconcile_line`), tests/tools/

## Assumptions / Open Questions
Seen 2026-12-23 about 07:45Z (testing-planner's own report): after a compaction it reread its note and the rules page only after four messages, a note update and a refused job approval. Nothing was lost.
- The owner was told the check looks only at the note's time and rules version. The code also checks for a NOW item and compares the note's time with the seat's last commit and dispatch. The defect the owner approved fixing, the early run, is unchanged by this.
- `compact_reconcile_line` already runs after a compaction but reports only the rules-page flag; extend it rather than add a second line.
- The transcript tail read by `last_activity` still holds the dispatches made before the compaction. Confirm this on a real transcript.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The state recorded for a compaction describes the note 5 to 34 minutes earlier. Work done in between is not seen, so a stale note is recorded as `current` and the seat gets no warning. Before this change the check after a compaction kept only the rules-page flag (tools/sessions/session_start_hook.py:235 at d69e67820).

## Approach
Reuse the existing check at the one moment that is certainly after the compaction.

## Revert Path
Revert the commit.

## Implementation Notes
- A seat in `COMPACTION_PILOT_SEATS` gets the full check from `compact_reconcile_line`, through `seat_notes.compacted_note_line`. Every other seat keeps the old code and text.
- Both rows are on the `precompact` kind, told apart by `check: before` and `check: after`. They go through the same writer, so to the host store.
- An error in the check is recorded as `unknown` and prints nothing. The card and the note are composed before the check runs.
- The present tests for this line used agent-working-implementer-u24, a listed seat since #1343. They now use rpg-designer-ubuntu, a roster seat outside the list; their expected texts are unchanged.

### Readers of `precompact` rows (searched 2026-12-25)
- By content: only `tools/agent-monitoring/context_pilot_report.py`. It now counts the two checks apart, and accepts an `after` row up to 60 s past the closing compaction.
- By kind only, no field read, so no change: `week_close.py` (fold and sweep), `week_close_nudge.py`, `monitoring_shard_paths.py`, `monitoring_store.py`, `monitoring_store_export.py` and `monitoring_store_compare.py`.
- `tools/sessions/settings_freshness.py` keeps its own list of kinds, for the "rows not in any commit" lines, without `precompact`. Not changed here: it was so before.

### Limits
- `current` can mean "no dispatch found in the part read": with 8 MiB the newest dispatch was out of reach in 8 of the 23 compactions that had one.
- Commits a seat makes in a worktree other than the one its session runs in are not seen by either check.

### Open follow-up
- Not done: after the merge, agent-working-planner-u24 checks that the first real compaction of a listed seat on u24 has a `before` and an `after` row in the host store.

## Test Summary
Light runner, 312 passed: the four test files for this check plus the session-start, append-only shard, settings-wiring and seat-note tests.
- On the old code 15 of the new or changed tests fail. With the 2 MiB value only the far-back dispatch test fails.
- Both sides of the 10-minute tolerance are tested, for a commit and for a dispatch: 9 minutes newer is current, 11 is stale.
- Not run: `tests/docs`, which the light runner refuses; left to CI.
- ruff and mypy add no new finding in the changed files against the base.

## Files Changed
- tools/sessions/seat_notes.py
- tools/sessions/session_start_hook.py
- tools/agent-monitoring/context_pilot_report.py
- tests/tools/test_session_start_compact.py
- tests/tools/test_context_pilot_report.py
- tests/tools/test_monitoring_store_only.py
- docs/agent-monitoring/schema.md
- docs/agent-monitoring/README.md
- docs/guides/agent_session_reset_boundaries.md

## Completion Summary
After a compaction, a seat with the compaction window has its note checked again with the full check, gets one line when the note is stale or missing, and the result is recorded beside the earlier one. The check on a real compaction is still open (Implementation Notes).
