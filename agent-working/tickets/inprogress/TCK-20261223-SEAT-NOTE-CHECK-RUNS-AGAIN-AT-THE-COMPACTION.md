---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION
phase: open
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION

## Title
The note check before a compaction runs up to 34 minutes early, so it can call an out-of-date note current

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner #1093 7982978801 item 2 approved this hook change ("Yes, as a follow-up"): its own small ticket, after the process epic's main pieces, through a reviewed PR. The compaction pilot report found that the PreCompact hook runs when the summary is precomputed (about 220k context), 5 to 34 minutes before the compaction happens.

## Scope
1. After a compaction (SessionStart, `source: compact`), a pilot seat's note is checked again with the full `precompact_state` check: missing note, no NOW item, older than the rules page, older than the seat's last commit or dispatch.
2. When the note is stale or missing at that point, SessionStart prints one line that names the reasons and says to update the note before any other step.
3. That second result is recorded, so a report can compare it with the earlier `precompact` row.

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
The state recorded for a compaction describes the note 5 to 34 minutes earlier. Work done in between is not seen, so a stale note is recorded as `current` and the seat gets no warning.

## Approach
Reuse the existing check at the one moment that is certainly after the compaction.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
