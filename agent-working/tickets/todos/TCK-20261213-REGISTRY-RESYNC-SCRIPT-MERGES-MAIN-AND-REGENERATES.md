---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES
phase: open
date: 2026-12-13
tags: [delivery, process-improvement]
---

# TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES

## Title
One script resyncs a branch with main: merge, regenerate the registry, check it, commit

## Status
OPEN

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 0

## Request Summary
Item 3 of the direction, second chore. Order (agent-working-planner-u24): 1 SEAT-COST measurement, 2 CONTEXT-SIZE check, 3 CARDS, 4 MERGE-READINESS, 5 REGISTRY-RESYNC, then router part B.
Owner direction #1093 7665933516 (2026-12-13; threshold 250k per #1093 7665975124), relayed by lead-planner-u24. Survey by an Explore subagent on origin/main dc6ff05c2. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
`tools/delivery/resync_main.sh`, run in a seat's worktree:
1. Check the tree is clean (monitoring shards may be committed first).
2. Fetch, then `git merge origin/main` (never a rebase).
3. Stop on any conflict other than docs/REGISTRY.yaml.
4. Regenerate REGISTRY.yaml, run `generate_registry.py --check`, and commit.
5. Print the new head, the main sha merged in, and the PR's own diff hash before and after, excluding the registry and shards.
It does not push.

## Out of Scope
- Untracking REGISTRY (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 would make this unneeded; say so in the script's header).

## Acceptance Criteria
1. Tests in a scratch repo: a REGISTRY-only conflict resolves; any other conflict stops with the merge aborted; an unchanged diff hash prints the same before and after.
2. Run tests/tools for it.

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2
- TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/ (README, schema.md)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/hooks/post-commit-reindex.sh, tools/generate_registry.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: agent tooling only; no simulation state.

## Problem
The REGISTRY resync is repeated by hand several times a day.

## Approach
A small script with one printed verdict.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
