---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-CCUSAGE-AND-OUR-TOKEN-REPORT-GIVE-THE-SAME-NUMBERS-FOR-ONE-DAY
phase: done
date: 2026-12-29
tags: [process-improvement]
---

# TCK-20261229-CCUSAGE-AND-OUR-TOKEN-REPORT-GIVE-THE-SAME-NUMBERS-FOR-ONE-DAY

## Title
Compare ccusage with our token report for one past day

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 1; src 0; layers 0

## Request Summary
Owner decision #1093 8177857682, part 3: run one existing cost tool beside our own numbers for the same past day. It replaces nothing.

## Scope
Tokens and cost in total, per model and per session, for one finished day on u24desktop. The tool's version is pinned and it only reads.

## Out of Scope
Adopting the tool: a separate choice of the owner. Real figures: they stay out of this repository.

## Acceptance Criteria
1. Both tools ran on the same day with the same time zone.
2. Every difference is explained.
3. The record says what each tool can do that the other cannot.

## Related Tickets
TCK-20261227-TOKEN-TOOLS-SKIP-SEATS-OUTSIDE-THE-REPO-FOLDER-AND-PRICE-ALL-MODELS-ALIKE

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/token_report.py

## Assumptions / Open Questions
One day on one host. That day had three models and 30 sessions.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Our cost numbers had never been checked against an outside tool.

## Approach
ccusage 20.1.4 (the newest release was hours old), installed without scripts and run in a sandbox with no network and read-only files, for 2026-12-27 UTC. Our token report of this branch for the same day.

## Revert Path
Nothing to revert.

## Implementation Notes
| Question | Result |
|---|---|
| Tokens, all four kinds | equal to the last token |
| Cost, with our price table given to ccusage | equal, in total |
| Cost, with its own price list and no network | the two main models have no price; the total is wrong by nearly everything, and only a field in the output says so |
| Per session | the totals are the same for each seat that had one session |
| Per seat, trigger, stage, merged PR | only our report has it |
| Run time | ccusage 2 seconds, ours 47 |
| Other | ccusage has a setting for telemetry; with network it was not tried |

## Test Summary
Both runs exited 0. Each model's cost in ccusage was recomputed by hand from our price table and is equal.

## Files Changed
This ticket.

## Completion Summary
Our numbers are right for that day. ccusage is a good outside check and much faster, but it cannot replace our report, because it knows no seats, triggers or PRs.
