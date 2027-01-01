---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-AFTER-REPORT
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-AFTER-REPORT

## Title
Before/after report six days after the cut

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C4 after-report, per piece (owner #1093 7879876328): for each piece (C3, C2, C1), run token_report --compare-at <that piece's go-live time> for the 6-day window after it, against the baseline; per-PR medians; publish next to the baseline and send to the lead.

## Out of Scope
Any tool change.

## Acceptance Criteria
AC1: report committed with the four metrics before and after, medians per PR.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC (parent); sequence in SEQUENCE.md of this folder.

## Related Docs
agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md @ 19902700f; design_review_v1.md and design_review_v2.md in the same folder; docs/guides/cross_session_messages.md; docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
none

## Related Code Areas
tools/sessions/, tools/agent-monitoring/token_report.py, registries/session_roles.yaml

## Assumptions / Open Questions
The plan at 19902700f governs; any departure goes back to the planner before code.
- Found 2026-12-25: the before and after numbers per window (tokens per PR, per changed line, PRs per day, peer share) are not affected by TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE, because they divide window totals. The "medians per PR" are: they read the per-PR rows. Use them only after that fix, or with a fixed PR list and a stop at each merge.

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
The owner asked for before and after from the cut.

## Approach
Run the C4 tool.

## Revert Path
Delete the report file.

## Implementation Notes
C3 and C2 were reported on 2026-12-29. C1 is the full switch to workers, 2026-12-26T15:15:42Z (#1093 8096321376), and was added on 2027-01-01 after its
six days had ended. Only changes are published, no amounts.

## Test Summary
Three comparison runs and two median runs of token_report.py ended with 0 and filled every section. The medians were read from one PR list per run.

## Files Changed
agent-working/agent-monitoring/reports/seat-comms-after-2026-12-29.md

## Completion Summary
The report compares six days before and after each of the three changes, with medians per PR and the reasons why no saving can be credited to one of them.
