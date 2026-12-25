---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT
phase: done
date: 2026-12-10
tags: [delivery, process-improvement]
---

# TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT

## Title
The REGISTRY regen commit after a merge has one parent, not two

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
The generated document registry is no longer committed and its regeneration hook is gone (#1171, ca6a3f470), so the commit this ticket describes is not made any more.

The owner approved the close in the to-do review (#1093 8067514804, 2026-12-25):
```
- TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT: close, retired
```

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Found on router v1 (#1088) and noted by lead-planner-u24 on 2026-12-10. Filed by agent-working-planner-u24 on 2026-12-10.

Twice, after a merge of origin/main (whether it stopped on REGISTRY first is not recorded), the hook's commit "auto-regenerate docs/REGISTRY.yaml after merge" came out with two parents:
- a9a193470: parents ef5ed5836 and b0fd0a505;
- 79156969f: parents 6358ca68b and cbe8613c4.

Each is a second merge commit instead of a plain commit on top of the merge (git log, executed).

**Update, 2026-12-10, third case (#1090 re-sync), which contradicts the "finished by `git commit`" reading.** `git merge --no-ff origin/main -m …` COMPLETED on its own: the output shows "Auto-merging docs/REGISTRY.yaml", "Merge made by the 'ort' strategy.", no CONFLICT line, and then "[registry-post-merge] docs/REGISTRY.yaml regenerated and committed". Even so, the hook's commit 2f7066ebb has two parents, a3882220 (the merge) and 8dd0572c9 (main). The implementer reports that no hand `git commit` was run (resync_merge.out, /mnt/data2/tmp-u24/t7_trace/). So the second parent appears on the plain post-merge path too. The cause is still untraced: MERGE_HEAD may still be present while post-merge runs, or another hook may also fire.

**Update, 2026-12-10, fourth case (the opposite path), from the planner branch.** A merge of origin/main 4ad0a5ca6 into agent-working-delivery-routes-tickets stopped on an add/add ticket conflict and was finished by `git commit` (merge f773401f6). The post-commit path then printed "[registry-post-commit] docs/REGISTRY.yaml regenerated and committed", and its regen commit a3b2b3e4b has ONE parent, f773401f6 (git log, executed). So on the evidence so far, the post-commit path gives one parent and the post-merge path (clean `git merge`, cases 1-3) gives two. Scope 1's trace should confirm this, then aim the fix at the post-merge hook.

It is harmless under squash merges, but it confuses reviewers and the lead's S7/S10 checks, and any non-squash merge would carry the extra merge.

Route: R1 (a small tools/hooks change, no gate change). Cost: a few lines in one shell script plus one test, under an hour.

## Scope
1. Trace first, with one run in a scratch clone, covering both paths: a clean `git merge --no-ff` (the post-merge hook) and a merge finished by `git commit` (the post-commit path, TCK-20261111-REGISTRY-REGEN-MISSES-A-MERGE-FINISHED-BY-COMMIT). Print whether `.git/MERGE_HEAD` exists when the hook commits, and which hooks fire. The cause is not known; the 2026-12-10 third case rules out "only the post-commit path".
2. Fix the cause the trace shows. The likely fix is to make the regen commit with HEAD as its only parent: for example, skip or defer the commit while MERGE_HEAD exists, or build it with `git commit-tree -p HEAD` plus `git update-ref`. Pick the smaller one and state why.
3. Tests in tests/tools that drive both a clean `git merge --no-ff` and a merge finished by `git commit` in a temporary repo, and assert that each regen commit has exactly one parent.

## Out of Scope
- The merge driver, `.gitattributes`, and the CI no-drift backstop test.
- Rebase and cherry-pick paths (unchanged; the CI test still covers them).

## Acceptance Criteria
1. After a clean `git merge --no-ff` and after a merge finished by `git commit`, the regen commit has one parent, HEAD, shown by the new tests.
2. Both paths still regenerate and commit once; existing hook tests pass.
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
Nothing was built (closed 2026-12-25).

## Test Summary
No tests: records and document wording only.

## Files Changed
This ticket.

## Completion Summary
Closed without a build. The generated document registry is no longer committed and its regeneration hook is gone (#1171, ca6a3f470), so the commit this ticket describes is not made any more.
