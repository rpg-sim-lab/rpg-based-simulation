---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT
phase: open
date: 2026-12-25
tags: [process-improvement]
---

# Plan: report branches that change the same files

New `tools/sessions/branch_overlap.py`. Read-only and advisory: exit 0 also when overlaps are found; exit 2 only when git cannot answer. No lock, no hook, no blocking.

## Steps
1. **Branches.** From `worktree_entries`: every worktree with a branch, except the main branch. Detached worktrees are counted in one line, not compared. `--base` (default `origin/main`). No fetch: the header prints the short sha and commit date of the base, so a stale base is visible.
2. **Finished branches.** Skip a branch whose tip equals a merged PR head (`prune_branches.fetch_prs`). When it returns None, compare all branches and say in the header that merged branches could not be filtered. `--no-gh` skips the call.
3. **Changed paths per branch.** `git diff --name-only --no-renames <merge-base> <tip>`, minus the paths whose blob at the tip equals the blob at the base ref (already landed; both absent counts as equal). Use one `git ls-tree -r <ref> -- <paths>` per ref, or `git diff --name-only <base> <tip> -- <paths>`; not one process per path.
4. **Planned paths.** For each `plan.md` under `agent-working/stored_artifacts/` or `agent-working/staging_artifacts/` among the branch's changed paths, read it from the tip and take, inside the first `##` section whose title starts with "Files" (any case), each backticked token that contains `/` and is made of `[A-Za-z0-9_./-]`. A token ending in `/` is a folder and overlaps every path below it. Print a planned path with the mark `(planned)`. Count plans read and plans that gave no path.
5. **Ignore list**, a constant tuple in the module, matched with `fnmatch`: `agent-working/agent-monitoring/*`, `agent-working/tickets/working_log.csv`, `docs/REGISTRY.yaml`. Keep it to these; each has a comment with the reason (per-branch shards or generated files).
6. **Pairs.** Every pair of branches with at least one common path, most common paths first, then by name. Print the two branch names, the count and at most 10 paths, then `... and N more`. `--branch <name>` limits to pairs with that branch. `--json` prints all paths.
7. **Two branches with the same tip, or where one contains the other** (`git merge-base --is-ancestor`), are stacked, not in conflict: list them in one separate line each and not among the pairs.

Keep it to about 200 lines, with typed functions and a pure `find_overlaps(sets)` that tests can call without git.

## Files
- `tools/sessions/branch_overlap.py` (new)
- `tests/tools/test_branch_overlap.py` (new)
- `docs/guides/cross_session_messages.md`

## Changes made while building
- Step 3: one `git diff --name-status` per pair of refs over the whole tree, then intersected. The status letter lets step 4 skip a deleted or moved-away `plan.md`.
- Step 7: containment comes from `git for-each-ref --contains=<tip>` (one call per branch), not `merge-base --is-ancestor`. A branch with no changed path is left out of the stacked lines; otherwise a new worktree at the base would be listed as contained in every branch.

## Not in this ticket
Uncommitted files, line-level conflicts, a scheduled run, a hook, any change to `prune_branches.py`, `launch.py` or `guard.py`.

## Durable state
None.
