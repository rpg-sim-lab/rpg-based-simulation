---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261212-REAL-TOKEN-USAGE-DROPS-TOOL-USE-ON-LATER-TRANSCRIPT-LINES
phase: done
date: 2026-12-12
tags: [process-improvement]
---

# TCK-20261212-REAL-TOKEN-USAGE-DROPS-TOOL-USE-ON-LATER-TRANSCRIPT-LINES

## Title
real_token_usage.py keeps only the first line's tool_use blocks of each request

## Status
DONE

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
Tool and Bash-family attribution misses most tool calls, so its shares are wrong (tools/agent-monitoring/real_token_usage.py:206-209, the repeat-key `continue` dropped later lines).

## Approach
Merge later lines' blocks into the request already recorded.

## Revert Path
Revert the one commit.

## Implementation Notes
`parse_transcript_file` now keeps a dict from request key to record index. A repeat key appends the later line's `tools` and `bash_commands` to that record with `dataclasses.replace`; usage stays the first line's, so token totals are unchanged. The `since` filter is unchanged: a line dated before `since` registers nothing, so a request whose first line falls before `since` is recorded from its first line on or after `since`, as before.

## Test Summary
- `pytest tests/tools/test_real_token_usage.py`: 22 passed, including the new `test_parse_transcript_file_keeps_tool_use_from_later_lines_of_one_request` (tool_use only on later lines of one request: the Read, Bash and its command are reported; the usage fields are the first line's; the next request stays tool-free).
- Scope 3, one measurement over `--since 2026-12-08` on this machine, old vs new code in one process (the transcripts grew by one request between the two parses, so totals differ slightly; ignore that):
  - text_only requests 162 -> 28.
  - Tool calls: Bash 33 -> 149, SendMessage 14 -> 34, ListAgents 1 -> 4, knowledge-search 1 -> 4, ToolSearch 1 -> 3, Read 0 -> 3, Edit 0 -> 2, Agent 0 -> 2, Write 0 -> 1.
  - Bash families: sed 7 -> 13, git fetch 2 -> 12, git show 3 -> 11, gh api 0 -> 8, git log 0 -> 5.
- Quoted old figures: `TCK-20260923-BASH-COMMAND-MIX-BASELINE` quotes real_token_usage-derived Bash-family shares (cd 22%, 24,875 calls) and `TCK-20260921-REAL-TOKEN-TELEMETRY` (test_plan) cites the tool; both are closed history, left as written. No doc under `docs/` quotes the tool or Bash-family figures.

## Files Changed
- tools/agent-monitoring/real_token_usage.py
- tests/tools/test_real_token_usage.py

## Completion Summary
A request written as several transcript lines now reports every line's tools and Bash commands; token totals unchanged; 22 tests pass. Measured shifts are in Test Summary.
