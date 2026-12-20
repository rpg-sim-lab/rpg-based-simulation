---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT
phase: open
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT

## Title
Port rpg-planner's host queue into the repo byte for byte, with planner-path approval, standing per-phase approval and prune rules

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
files 12; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C3 at 19902700f, all conditions as written there: byte-for-byte copies of host_ask/host_approve/host_wait, host_runner v5, busy_gate.sh v4 (runner and kits), busy_gate_with_light_jobs.sh (kits only), rpg_light.sh; registries/host_queue.yaml for classes, floors and the queue root (env or flag, no host path in tracked code); approval paths (rpg-planner reviews measure/sim/probe/behaviour/rpg-lane kits and testing kit #2; the asking seat's planner approves plain non-measure jobs under the limits); standing per-phase approval as a ledger row with expiry; approver from the session binding, fail closed, refused for per_ticket roles; 60-min cap only on the planner path; --max-wait leading to waiting_host; prune rules; holder job id exported; rule text in delivery_process.md l.121 and the cards. Switch at an empty queue, never two queues side by side. Reviews: rpg-planner, testing-planner.

## Out of Scope
busy_gate v5-light switch (C3b), per-job cwd and environment allow-list (C3c).

## Acceptance Criteria
AC1: the rpg dry-run cases pass on the ported copies with byte-identical scripts. AC2: refusal tests (no MemoryMax or timeout on the planner path, pending measure ask, per_ticket approver, missing binding). AC3: standing approval claims matching jobs and refuses a path outside its roots. AC4: prune skips keep-marked, pre-port, open-ticket and PR-cited folders and logs each prune with its size.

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
The host queue lives outside the repo, every job needs rpg-planner's approval, and other seats still ask by message.

## Approach
Port it with its behaviour, add the planner path.

## Revert Path
Switch the runner back to the lib/ copies, which stay as the cited versions.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
