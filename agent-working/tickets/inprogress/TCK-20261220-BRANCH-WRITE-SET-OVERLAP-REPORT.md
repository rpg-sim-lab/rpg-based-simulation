---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT
phase: open
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT

## Title
No tool shows two live branches touching the same files: advisory overlap report from live branch diffs and plan file lists

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
Report-only script: for each live worktree branch, the changed files vs origin/main merge-base plus the 'Files' list of its plan.md; print pairs of branches with overlapping paths. Advisory; no locks, no blocking.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. Report lists overlapping pairs with paths. 2. False positives (e.g. monitoring shards, REGISTRY.yaml) excluded by a short ignore list. 3. Tests on a scratch repo.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/, tests/tools/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None: report-only.

## Problem
The lead tracks branch file sets by hand to warn about conflicts.

## Approach
git diff --name-only per branch; set intersection.

## Revert Path
Revert this ticket's PR. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
