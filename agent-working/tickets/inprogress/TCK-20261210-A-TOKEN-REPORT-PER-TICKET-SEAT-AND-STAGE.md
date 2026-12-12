---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE
phase: open
date: 2026-12-10
tags: [delivery, process-improvement]
---

# TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE

## Title
A read-only token report: tokens per merged PR line, per seat and per stage, from the local session transcripts

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Owner decision, #1045 (comment after 7580708919), relayed by lead-planner-u24 on 2026-12-10: the owner cares about tokens more than wall time. Filed by agent-working-planner-u24 on 2026-12-10.

Starting point: the lead's one-off read-only trace, /mnt/data2/tmp-u24/token_trace.py (79 lines, outside the repo). Over 7 days it found:
- 8.2B cache-read tokens;
- 56% of them in coordination seats;
- 88% of calls coming after peer messages.

These totals are too high. The trace of that date added usage once per transcript line, and one API message is written as several lines (one per content block) that repeat the same usage. The lead fixed the trace on 2026-12-12 (old copy: token_trace.v1.py). Over the 7 days to 2026-12-12, windowed by message timestamp: cache-read 6.95B by line, 4.18B by message id (16987 calls). Coordination seats are 57.5% and calls after a peer message 87%, so the shares hold. A file's modification time is not the window: counting every message in files changed in the window gives 10.3B.

## Scope
1. A new `tools/agent-monitoring/token_report.py`. It is read-only: it reads `~/.claude/projects/-mnt-data-Working-rpg-based-simulation*/**/*.jsonl` and prints a report. It writes nothing into the repo or the transcripts.
2. Per assistant message, counted once per `message.id` across all files and placed in the window by its own timestamp, it takes the token usage fields (input, output, cache-creation, cache-read), the timestamp, and the session's seat name (agentName or customTitle).
3. Attribution:
   - **Per seat:** the session's name.
   - **Per stage:** a heuristic, labelled as one (plan, implement, test, close, review, relay). Relay first; else the turn's tool calls decide; an S-step it names (S9, S10) counts only when the turn has no tool signal. Changed from "the ticket phase or the last S-step it names" by agent-working-planner-u24 on 2026-12-12: mentions alone put seats that run no tests in "test".
   - **Per trigger:** user, peer_message, bg_task or system, as in the lead's trace.
   - **Per ticket and PR:** a message counts for a ticket when its turn names the ticket id, the PR number or the branch.
4. A per-merged-PR row: tokens by seat, merged lines (additions + deletions from `gh pr view --json additions,deletions`), and tokens per merged line. Plus the share spent on relay and coordination turns, meaning turns triggered by a peer message whose reply is only a message.
5. Output: a table per PR, medians over a window (`--days N`, `--prs 1083 1084 …`), and the top 10 most expensive turn kinds.

## Out of Scope
- Changing any seat's behaviour; this only measures.
- Sending transcript content anywhere. Output is counts only, with no message text.

## Acceptance Criteria
1. On a fixture directory of 3 small synthetic transcripts, the per-seat, per-trigger and per-PR totals equal hand sums, including a message split over several lines with repeated usage.
2. Its 7-day totals match the lead's trace, as fixed to count each message id once, within 1% for the same window, or the difference is explained. The report states how far the per-line count (token_trace.v1.py) is from it.
3. No message text appears in the output; a test checks this.
4. Before the S10: the new test file, ruff, and mypy_gate with a fresh cache and the versions asserted.

## Related Tickets
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY (part A states its saving in tokens)
- TCK-20261210-ROUTE-V2-PART-B-REROUTE-REPORTS-ROSTER-AND-SELECTOR-CALL

## Related Docs
- docs/agent-monitoring/

## Related Stored Artifacts
None.

## Related Code Areas
- tools/agent-monitoring/
- /mnt/data2/tmp-u24/process_timing/process_timing.py (wall-time sibling)

## Assumptions / Open Questions
- Transcript format: the usage fields sit on assistant message records. The plan confirms this on a real file before any code.
- Privacy: transcripts can hold user text, so the tool prints numbers and ids only.

## Durable state, lifecycle and clocks
N/A: a read-only report.

## Problem
Nothing measures where tokens go per ticket, seat or stage, so process changes can't be weighed by the cost the owner cares about most.

## Approach
Generalise the lead's trace into a tested, read-only report keyed by PR, seat, stage and trigger.

## Revert Path
Delete the module and its test.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
