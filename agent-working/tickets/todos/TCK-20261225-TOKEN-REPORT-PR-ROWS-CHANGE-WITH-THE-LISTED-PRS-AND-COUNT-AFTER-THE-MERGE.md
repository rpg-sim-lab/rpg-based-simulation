---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE
phase: open
date: 2026-12-25
tags: [ai, governance, delivery]
---

# TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE

## Title
token_report's per-PR rows change with the PRs listed and count work after the merge

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Asked for by lead-planner-u24 on 2026-12-25, after the background-worker trial compared PRs with `token_report.py --prs` and reported a saving that a recount did not support.

## Scope
- Match turns against one fixed set of merged PRs, whatever `--prs` lists; `--prs` only picks the rows to print.
- Stop counting a PR at its merge for messages matched by name, as the branch rule already does. Print what came after the merge as its own column, so nothing is hidden.
- Say in the report which set was used, and warn when a printed PR is older than the oldest PR of that set.
- Update the section "Token Report per Ticket, Seat and Stage" in the agent-monitoring README.

## Out of Scope
The per-seat table and the cut metrics: they divide a window's tokens by the PRs merged in it and use no per-PR matching. The trial's own count, which is fixed until the trial ends.

## Acceptance Criteria
- AC1: a test shows that one PR's row is the same when it is listed alone and with others, using a turn that names two PRs.
- AC2: a test shows that a message after the merge is not in the PR's total and is in the new column.
- AC3: on the real transcripts, the row of #1375 is equal with two and with nine PRs listed (`--until` fixed).
- AC4: when `gh` fails, the report says so as it does today and prints no per-PR table.

## Related Tickets
TCK-20261210-A-TOKEN-REPORT-PER-TICKET-SEAT-AND-STAGE (built it); TCK-20261219-SEAT-COMMS-AFTER-REPORT (its "medians per PR" read these rows); TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
none

## Related Code Areas
tools/agent-monitoring/token_report.py, tools/agent-monitoring/token_report_metrics.py, tests/tools/test_token_report.py

## Assumptions / Open Questions
- Which fixed set: every PR merged in the transcripts' time span is the most honest, but one large `gh pr list` call returned a 502 on 2026-12-25. Reading in pages, or a saved list, may be needed.
- The even split between the PRs a turn names stays a rule of thumb.

## Durable state, lifecycle and clocks
N/A: read-only report.

## Problem
A message on no PR branch counts for every listed PR its turn names, split evenly. So the row of one PR depends on which others are listed: the planner's share of #1375 read 18.6M tokens with two PRs listed and 11.5M with nine. Turns after the merge count too: for #1238 that was 12.9M on top of 27.4M in the recount. Older PRs collect more of it, so a before-and-after comparison is biased towards "cheaper now".

## Approach
Build the matcher from the fixed set and pass `--prs` only to the printing step.

## Revert Path
Revert the PR; nothing is stored.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
