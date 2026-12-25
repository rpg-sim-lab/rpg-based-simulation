---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT

## Title
No tool shows two live branches touching the same files: advisory overlap report from live branch diffs and plan file lists

## Status
DONE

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
`tools/sessions/branch_overlap.py`, following plan.md; the two small changes are under "Changes made while building" there. It reuses `_worktree_entries`, `fetch_prs` and `PrData`.

## Test Summary
The light script on `tests/tools/test_branch_overlap.py` and `tests/tools/test_agent_working_paths_guard.py`: 23 passed. ruff was not run (no allow rule).
Run on u24 by agent-working-planner-u24, 2026-12-25, against main ce3f485c5:

| | without gh | with gh |
|---|---|---|
| time | 4.6 s | 13.1 s |
| branches compared | 84 | 55 (29 merged ones skipped) |
| overlapping pairs | 287 | 48 |

Known gap: 11 of the 13 plan.md files read gave no planned path, because plans name their files in free form. The report shows both counts; in practice it rests on the changed files.

## Files Changed
- `tools/sessions/branch_overlap.py` (new)
- `tests/tools/test_branch_overlap.py` (new)
- `docs/guides/cross_session_messages.md`

## Completion Summary
An advisory report lists pairs of live worktree branches with overlapping paths, ignores monitoring shards, the working log and `docs/REGISTRY.yaml`, and lists stacked branches apart. On this host it found 48 overlapping pairs among 55 unmerged branches.
