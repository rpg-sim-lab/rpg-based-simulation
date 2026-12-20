---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE
phase: open
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Title
Planners start and end per-ticket implementers headless: launch.py --headless/--wait/--runs/--reconcile/--stop/--end, run state, slots, permissions, start pack

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 14; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan sections 1.1-1.6 and C1. Step 0 is a spike on one real aw ticket, results in investigation.md: SessionStart and card injection on -p and -p --resume; --permission-prompts none and the needed allows; stream-json flags; supervisor choice; resume vs fresh cost; start-pack size; planner wake-up after a /clear; and the deadlock pass criteria (a) AskUserQuestion, (b) an ask-list command on a scratch tree, (c) a tool outside the allows file, (d) a hang past the timeout, each ending the phase as question/blocked/stalled with no wait. If any case can still wait on a prompt, the epic does not stop (owner #1093 7865202618): that phase runs as an interactive session with Remote Control on (e.g. in tmux), so the prompt reaches the owner's app. Prompts-off stays the primary design; the fallback covers only cases the spike cannot close. investigation.md records which cases need it and how the launcher picks the mode per phase. Reconcile and the timeout apply to the fallback too, so an unanswered prompt ends as stalled. Report the spike result to the lead either way. Then: slot binding, detached supervisor, run state under the session-roles state root, reconcile at planner SessionStart, --wait waiter, --stop, --end (D4: removes a per-ticket worktree only when run closed, PR merged, status clean, branch merged), session_roles lifetime and phases fields, max_sessions raised, function cards (never /clear, never restate, denied call ends blocked, no pytest outside the queue, planner carries ride-alongs).

## Out of Scope
Status lines (C2), the host queue (C3), go-live (C5), any CLAUDE.md or settings edit (C5 bundle).

## Acceptance Criteria
AC1: spike results recorded, all four deadlock cases end with a recorded status. AC2: a resumed phase gets its role card. AC3: a killed run becomes died and a silent one stalled via reconcile. AC4: --end refuses unless all four D4 checks pass. AC5: tests for command build, slot binding with lease, resume role resolution, reconcile, stop, fail-closed build without plan.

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
Long-lived implementers need owner /clears and restatement rounds; most of their tokens are context re-reads triggered by peer messages.

## Approach
Detached per-phase claude -p runs started and ended by planners; plan sections 1.1-1.6.

## Revert Path
Revert the PR; long-lived implementer cards are untouched until C5.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
