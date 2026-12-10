---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT
phase: open
date: 2026-12-10
tags: [delivery, process-improvement]
---

# TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT

## Title
The REGISTRY regen commit after a merge finished by `git commit` has one parent, not two

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Found on router v1 (#1088) and noted by lead-planner-u24 on 2026-12-10. Filed by agent-working-planner-u24 on 2026-12-10.

Twice, a merge of origin/main stopped on a docs/REGISTRY.yaml conflict and was finished by `git commit`, and both times the hook's commit "auto-regenerate docs/REGISTRY.yaml after merge" came out with two parents:
- a9a193470: parents ef5ed5836 and b0fd0a505;
- 79156969f: parents 6358ca68b and cbe8613c4.

Each is a second merge commit instead of a plain commit on top of the merge (git log, executed).

It is harmless under squash merges, but it confuses reviewers and the lead's S7/S10 checks, and any non-squash merge would carry the extra merge.

Route: R1 (a small tools/hooks change, no gate change). Cost: a few lines in one shell script plus one test, under an hour.

## Scope
1. Trace first, with one run in a scratch clone. Confirm that `.git/MERGE_HEAD` still exists when `tools/hooks/registry_post_merge_regen.sh` runs from the post-commit path (TCK-20261111-REGISTRY-REGEN-MISSES-A-MERGE-FINISHED-BY-COMMIT). That is inferred today, from reading the script's plain `git commit` at l.49, and has not been traced.
2. Fix the cause the trace shows. The likely fix is to make the regen commit with HEAD as its only parent: for example, skip or defer the commit while MERGE_HEAD exists, or build it with `git commit-tree -p HEAD` plus `git update-ref`. Pick the smaller one and state why.
3. One test in tests/tools that drives a conflicted merge finished by `git commit` in a temporary repo and asserts the regen commit has exactly one parent. The plain post-merge path keeps its current behaviour.

## Out of Scope
- The merge driver, `.gitattributes`, and the CI no-drift backstop test.
- Rebase and cherry-pick paths (unchanged; the CI test still covers them).

## Acceptance Criteria
1. After a conflicted merge finished by `git commit`, the regen commit has one parent, HEAD, shown by the new test.
2. The plain `git merge` path still regenerates and commits once; existing hook tests pass.
3. Before the S10: tests/tools for the hook, every `git grep -l registry_post_merge_regen` hit in tests/, and shellcheck if available.

## Related Tickets
- TCK-20261111-REGISTRY-REGEN-MISSES-A-MERGE-FINISHED-BY-COMMIT (the post-commit path)
- TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX (the hook)
- TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY (where it was seen)

## Related Docs
- CLAUDE.md "After Work" (REGISTRY driver paragraph: read only, no edit)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/hooks/registry_post_merge_regen.sh
- the post-commit hook install path (`make install-hooks`)

## Assumptions / Open Questions
- The two-parent cause is inferred; Scope 1 traces it before any change.
- Context scan: a git grep over tools/hooks and the two related tickets. search_docs is run at dispatch.

## Durable state, lifecycle and clocks
N/A: a git hook; nothing durable.

## Problem
A merge finished by `git commit` leaves the hook's REGISTRY commit as a second merge commit with main as a parent, so heads look odd in S7/S10 checks.

## Approach
Trace whether MERGE_HEAD is present when the hook commits, then commit the regen with HEAD as its only parent.

## Revert Path
Revert the PR; the hook goes back to its plain `git commit`.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
