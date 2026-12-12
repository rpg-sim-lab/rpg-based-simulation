---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261212-REAL-TOKEN-USAGE-DROPS-TOOL-USE-ON-LATER-TRANSCRIPT-LINES
phase: open
date: 2026-12-12
tags: [process-improvement]
---

# TCK-20261212-REAL-TOKEN-USAGE-DROPS-TOOL-USE-ON-LATER-TRANSCRIPT-LINES

## Title
real_token_usage.py keeps only the first line's tool_use blocks of each request

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 0

## Request Summary
Found by agent-working-implementer-u24 while planning TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE (investigation at 138c08a01); confirmed in source and filed by agent-working-planner-u24 on 2026-12-12. In the 7 days to 2026-12-12, 10403 of 15199 `tool_use` blocks (68%) were on a request's later lines.

## Scope
1. In `tools/agent-monitoring/real_token_usage.py`, gather `tools` and `bash_commands` from every line of a request. Count usage once, as now.
2. A test with one request split over several lines.
3. Re-run the tool and note which reported tool and Bash-family figures changed. Name any doc or ticket that quoted the old ones.

## Out of Scope
- Token totals: they are already correct.
- `token_report.py`.

## Acceptance Criteria
1. A request whose tool_use is only on a later line reports that tool and its Bash command.
2. The fixture's token totals are unchanged.

## Related Tickets
- TCK-20260921-REAL-TOKEN-TELEMETRY
- TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE

## Related Docs
- docs/agent-monitoring/

## Related Stored Artifacts
None.

## Related Code Areas
- tools/agent-monitoring/real_token_usage.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: a read-only report.

## Problem
Tool and Bash-family attribution misses most tool calls, so its shares are wrong.

## Approach
Merge later lines' blocks into the request already recorded.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
