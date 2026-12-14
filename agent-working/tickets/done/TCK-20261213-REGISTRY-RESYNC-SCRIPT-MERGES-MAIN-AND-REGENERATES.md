---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES
phase: done
date: 2026-12-13
tags: [delivery, process-improvement]
---

# TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES

## Title
One script resyncs a branch with main: merge, regenerate the registry, check it, commit

## Status
DONE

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
A small script with one printed verdict. Plan by agent-working-planner-u24, 12-13; owner go 12-13 21:10 via the lead, #1093. The script runs after MERGE-READINESS lands and reuses that ticket's own-diff hash.
- `tools/delivery/resync_main.sh [--push]`, `set -euo pipefail`. Exit 0 = done or already up to date; 1 = stopped; 2 = usage.
- Refuses to run on `main`, on a detached HEAD, or on a dirty tree. If only monitoring shards are dirty, it prints the commit command to run first and does not commit them itself.
- `old_main=$(git rev-parse origin/main)`, then `before=$(python3 tools/delivery/merge_ready.py --own-diff-hash $old_main HEAD)`, then `git fetch -q origin main`.
- If HEAD already contains origin/main, it prints "up to date" and exits 0.
- `git -c merge.registry-regen.driver= merge --no-ff --no-commit origin/main` (never a rebase).
  - If the unmerged paths are exactly `docs/REGISTRY.yaml`: continue.
  - Any other unmerged path: `git merge --abort`, print the paths, exit 1.
- In both the clean and the registry-only case, before committing: run `python3 tools/generate_registry.py`, `git add docs/REGISTRY.yaml`, then `generate_registry.py --check`, which must exit 0 (else abort, exit 1). Then `git commit --no-edit`. The result is one merge commit with two parents, and no separate regen commit, so this path avoids the one-parent problem in TCK-20261210-THE-REGISTRY-REGEN-COMMIT-AFTER-A-CONFLICTED-MERGE-HAS-ONE-PARENT. The post-commit hook then finds the registry in sync.
- It prints the branch, the old head, the new head, the main sha merged in, and `own diff: <before> -> <after> UNCHANGED|CHANGED`. `after` is the own-diff hash against the new origin/main.
- `--push` runs `git push origin HEAD:refs/heads/<branch>`: a plain push, never forced, used only when the seat's planner has said go (12-10 rule). Without the flag it prints that push command.
- The header comment says TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 would make the script unneeded.
- Tests (`tests/tools/test_delivery_resync_main.py`, scratch repos as in tests/tools/test_post_commit_registry_regen.py: a bare origin, a clone and a stub generate_registry.py):
  - a registry-only conflict resolves into one two-parent merge commit and `--check` passes;
  - any other conflict exits 1 with no MERGE_HEAD and HEAD unchanged;
  - a registry-only change prints UNCHANGED;
  - an own-file change on main touching the branch's file prints CHANGED only if the own diff changes;
  - dirty, main and detached each refuse;
  - up to date;
  - `--push` reaches the bare origin.

## Revert Path
Revert the PR.

## Implementation Notes
- Follows the Approach. `--push` is the only way it pushes; the Scope line "It does not push" is the default.
- A branch with no own change has no diff to hash (`merge_ready.py` errors on an empty one), so the script reports it as `empty`.
- It also refuses when a merge is already in progress, so its abort can never undo someone's own merge.
- The abort stages `docs/REGISTRY.yaml` before `git merge --abort`, so a regenerated copy is undone too.
- git prints `error: cannot run` while merging: that is the empty driver doing its job.
- After review 1129#7691811392: a failed `merge --abort` prints STOPPED and exits 1; every step uses the main sha read once; only stdout becomes the hash.


## Test Summary
- Tests: run on GitHub CI (owner #1093 7678196033), not locally. CI GREEN at ad83b33eb (24 contexts, none failing), including `tests/tools/test_delivery_resync_main.py`.
- Planner review: CHANGES REQUESTED 1129#7691811392, APPROVE 1129#7692234024.
- Local: `bash -n` clean; shellcheck is not installed. A hand run in a scratch repo resolved a registry-only conflict (rc 0, UNCHANGED) and aborted on a failing generator (rc 1, clean tree).


## Files Changed
- `tools/delivery/resync_main.sh` (new)
- `tests/tools/test_delivery_resync_main.py` (new)


## Completion Summary
`tools/delivery/resync_main.sh [--push]` merges origin/main into a feature branch in one two-parent commit, regenerates docs/REGISTRY.yaml, stops on any other conflict and says whether the branch's own diff changed. It pushes only with `--push`.

Docs search: no doc required or candidate.
