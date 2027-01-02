---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-GO-LIVE
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-GO-LIVE

## Title
Cut over to per-ticket implementers, status lines and the host queue, with the one owner diff bundle

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P1

## Route
R2

## Estimate
files 10; src 0; layers 1

## Disposition
SUPERSEDED

## Disposition Rationale
The single cut that this ticket planned was replaced by one start per piece (#1093 7879876328). All three pieces are live, each through its own PR, and the after-report left this ticket for TCK-20261219-SEAT-COMMS-AFTER-REPORT. The start times stand in agent-working/agent-monitoring/reports/seat-comms-after-2026-12-29.md:16 and agent-working/agent-monitoring/reports/seat-comms-after-2026-12-29.md:54. Nothing is left to build here.

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C5, amended by owner #1093 7879876328 (2026-12-20). Go-live is per piece and not gated on RPG work (the lane B people-taboo PR and lane A item 2 PR2 are no longer gates). C3 host lock: goes live once merged, at an empty queue with the runner idle. C2 status lines: go live once merged. C1 headless implementers: go live once merged; an implementer mid-ticket at that cut finishes the ticket in its current session, and every new ticket after the cut starts headless. Each piece's go-live date is recorded in the epic and the baseline report. Each piece's owner diffs go to the lead bundled before that piece goes live. Bundle to the lead as exact diffs, approved by the owner before the piece that needs them goes live: CLAUDE.md l.109-110 (per-ticket implementer exemption, D1 b), host-run rule; settings (D2 b lead no-code merge on READY with pinned head; hook entries only if needed); registries/headless/<role>.json allows if the spike needs them; session_authority.yaml D4 grant (stating that --end runs git worktree remove, an ask-list action). Steps per piece: C3: the queue becomes the only host path. C2: planners stop fyi/ack. C1: flip lifetime, regenerate cards. Record each cut time.

Moved here from TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS (planner ruling 2026-12-23):
- C1's cut time (the go-live of headless workers). Known cuts: C3 2026-12-21T18:51:14Z, C2 2026-12-22T08:43:11Z.
- The after-report. It prints both baseline differences next to its verdict (+13.3% modelled cost per src PR, +14.6% per changed src+data line). The noise band is 0.15 and is not moved after the first after-window is read; a change just over 15% is weak evidence.
- Check headless attribution on a real run record (first one: r20261223041456-843cfa).

## Out of Scope
Building C1-C4.

## Acceptance Criteria
AC1: each piece's go-live conditions checked with evidence (merged; for C3 an empty queue). AC2: the owner approval comment id for each piece's bundle cited. AC3: each piece's cut time recorded in the epic and the baseline report.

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

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
The change needs one coordinated cut with no half-done work moving.

## Approach
Gate, one bundle, one switch.

## Revert Path
Flip lifetime back and regenerate the cards.

## Implementation Notes
| Piece | Live since | Merged as | Owner's approval |
|---|---|---|---|
| C3 host queue | 2026-12-21T18:51:14Z | #1184, #1202 | #1093 7921008571 |
| C2 status lines | 2026-12-22T08:43:11Z | #1218, #1220 | #1093 7865194672 |
| C1 background workers | first runs 2026-12-23; full switch 2026-12-26T15:15:42Z | #1243, #1247, #1252 | #1093 7978657505, 7984123846, 8096321376 |

- AC1: all three are merged. That the queue was empty at the start of C3 is not shown by a record I found.
- AC2: met, see the table. AC3: met, in the after-report and in the epic.
- Headless attribution on a real run: `startup_inventory.py --days 4` gives 99 worker sessions their role (90 rpg-implementer, 7 testing-implementer, 2 agent-working-implementer-u24).

## Test Summary
No code. The figures come from read-only runs on u24desktop on 2027-01-02.

## Files Changed
this ticket

## Completion Summary
The host queue, the status lines and the background workers are all in use; start times and approvals are in the table.
