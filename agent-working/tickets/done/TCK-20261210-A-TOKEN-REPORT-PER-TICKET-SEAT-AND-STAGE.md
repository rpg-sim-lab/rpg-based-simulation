---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE
phase: done
date: 2026-12-10
tags: [delivery, process-improvement]
---

# TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE

## Title
A read-only token report: tokens per merged PR line, per seat and per stage, from the local session transcripts

## Status
DONE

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
   - **Per stage:** a heuristic, labelled as one (plan, implement, test, close, review, relay). Relay first; else the turn's tool calls decide; an S-step it names (S9, S10) counts only when the turn has no tool signal, and is labelled `(mention only)`. Changed from "the ticket phase or the last S-step it names" by agent-working-planner-u24 on 2026-12-12: mentions alone put seats that run no tests in "test".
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
- agent-working/stored_artifacts/TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE/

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

Covers: any seat, merged PR and time window on this host, taken from the transcripts and PR data, with no per-seat or per-PR case (line written at close).

## Revert Path
Delete the module and its test.

## Implementation Notes
- `tools/agent-monitoring/token_report.py`: stdlib, read-only, prints to stdout. Plan approved by agent-working-planner-u24 with three changes (R1 to R3), recorded in the plan.
- Stage: tool calls decide, an S9 or S10 mention counts only when the turn has no tool call that signals a stage (planner ruling). A command signals only when the program runs, so `grep pytest` is not a test.
- PR file lists come from one `gh pr view` per listed PR: asking `gh pr list` for `files` failed at the larger limits.
- The unattributed share is over the window's tokens, not all history.
- Found while building: `tools/agent-monitoring/real_token_usage.py` keeps only the first line's blocks of a message, so its tool attribution misses most `tool_use` blocks (10403 of 15199 at the time of the check). Token totals are unaffected. Not changed here; the planner files the follow-up.

## Test Summary
Kit run 2026-12-12T10:08:33Z to 10:13:14Z on `df3ff2abb` (host slot from rpg-planner): `tests/tools/test_token_report.py` 22 passed; 33 other test files that name a changed or imported module passed; ruff clean on the two new files; mypy_gate with a fresh cache (mypy 2.4.1) 0 new errors; registry in sync.

AC2, same window (7 days to 2026-12-12T10:13Z), read-only runs back to back:

| | report | trace counted by message id | trace counted by line |
|---|---|---|---|
| messages | 17,452 | 17,457 | 29,275 |
| cache read | 4,275.4M | 4,276.3M | 7,124.6M |

Difference from the fixed trace: 0.03% on messages, 0.02% on cache read. Counted by line, cache read is 1.67x (the report prints 7,124.7M).

The per-trigger split differs, and this is expected: the report reads the turn's `turnOrigin`, the trace matches text in the user row. Report against trace, calls: peer message 15,340 / 15,156; background task 1,256 / 1,240; user 805 / 1,052; system 51 / 9.

## Files Changed
- `tools/agent-monitoring/token_report.py` (new)
- `tests/tools/test_token_report.py` (new)
- `docs/agent-monitoring/README.md`
- `docs/guides/cross_session_messages.md` (the planner's approval-log wording, carried in this PR)

## Completion Summary
The report gives tokens per seat, seat kind, trigger, stage and merged PR, with tokens per merged line and the relay share, and prints no message text. AC1, AC3 and AC4 are covered by the tests and the run above; AC2 by the table.

Limits: the stage is a heuristic, and a turn with no tool signal that mentions S9 or S10 is shown as `test (mention only)` or `close (mention only)`, which is not evidence of test or close work. A peer message that arrives inside a running turn does not change that turn's trigger. PR rows cover all transcripts present, so they are not a subset of the window total. The report reads only this host's transcripts.
