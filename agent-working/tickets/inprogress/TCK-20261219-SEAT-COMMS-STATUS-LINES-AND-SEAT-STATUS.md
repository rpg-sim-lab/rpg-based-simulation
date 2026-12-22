---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS
phase: open
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS

## Title
fyi/ack become status lines; seat_status.py for the lead; needs_user flag; Stop-time advisory for owner questions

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
files 8; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C2 and section 2. status_lines.py post|read under the state root (flock appends, read cursors, rotation at 1 MB); a finished phase can post to a designer subscriber; seat_status.py (seats x tickets from run records, host queue state, unread lines per seat); needs_user on run records; Stop-time advisory (unread count only on change; flag a long-lived non-lead seat ending its turn with a question to the user), in the existing hook script where possible; cross_session_messages.md rewrite (messages only for blocking questions, findings, authority decisions). D1 (b): SessionStart(compact) runs the handover reconcile check and asks for a /clear only when it fails.

## Out of Scope
Settings or CLAUDE.md edits (C5 bundle).

## Acceptance Criteria
AC1: post/read/cursor and concurrent-append tests. AC2: the advisory fires only for long-lived non-lead seats. AC3: seat_status prints the three views from fixtures. AC4: the compact reconcile check has a pass and a fail test. AC5: an urgent line is durably written, the poster is told whom to wake (recipient, or fallback when none is live), and it is never silently dropped.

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
fyi and ack messages start peer-triggered turns that re-read whole contexts; the lead reads transcripts to see state.

## Approach
Status files and one read-only status view.

## Revert Path
Revert the PR.

## Implementation Notes
Built to plan Revision 2.1. `needs_user` on run records and the designer-subscriber wiring wait for C1; the `.claude/settings.json` `Stop` entry and card edits are C5, so the Scope lines naming them are not done here.
- The urgent path tests for a live session with `state.read_instance` + `state.liveness` (the plan named `find_session_instance`, which maps a session id to a seat; corrected in plan.md, planner agreed 12-22). No instance record counts as not live.
- Rotation: the previous generation keeps every line some known reader has not read, plus the current file; nothing unread is dropped.
- Stop output shape confirmed against the hooks reference (12-22). The reference now also lists `additionalContext` for Stop; the plan's `decision: block` is kept.
- The queue view also counts `stopped` jobs; the live v6 ledger has the same 14-column header as `ledger.HEADER`.
- One sentence added to the guide intro: `fyi`/`ack` in plan 9.0/9.2 are now status lines.

## Test Summary

## Files Changed

## Completion Summary
