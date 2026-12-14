---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan

Written by agent-working-planner-u24 (owner go 12-13 21:10, via the lead, #1093). The implementer may change the details, but changes to scope or to the verdict rules come back to me.

## Files
1. `tools/delivery/merge_ready.py` (new).
2. `tests/tools/test_delivery_merge_ready.py` (new).
3. No doc edit in this PR. At close, run docs_search. Any line for `docs/guides/delivery_process.md` "PR Lifecycle" is drafted in the ticket and sent to me; that page's wording belongs to the ubuntu agent-working-planner.

## CLI
- `merge_ready.py --pr N [--approved-head SHA]`: prints one line per check, then `VERDICT: READY` or `VERDICT: NOT READY (<failed check names>)`. Exit 0 READY, 1 NOT READY, 2 usage or internal error.
- `merge_ready.py --own-diff-hash BASE HEAD`: prints the sha256 of the own diff. The resync script uses this mode.

## Steps
All commands go through one `CommandRunner` (pr_status's), so tests fake them all. The only write is `git fetch -q origin main <headRefName>`.

1. **pr**: `gh pr view N --json number,state,isDraft,headRefOid,headRefName,baseRefName,body`. Fails unless the state is OPEN, isDraft is false and baseRefName is main.
2. **head**: `git ls-remote origin refs/heads/<headRefName>` must equal headRefOid. A full 40-hex sha is required (`HEAD_RE`).
3. **ci**: `compute_pr_status(pr=N)`. Passes only when the verdict is GREEN, and the verdict's head_sha must equal headRefOid. PENDING, FAILING, ABSENT and UNKNOWN each fail, and the line names which. It never waits; rerun the script later.
4. **ahead/behind**: from `base_lines` (or the same rev-list). Information only: being behind main is not a failure, because merge-tree decides.
5. **merge-tree**: `merge_tree_line`. Fails on CONFLICTS or NOT CHECKED, and lists the conflicted paths.
6. **since-approved** (with `--approved-head` only):
   - Fails if the own-diff hash of headRefOid differs from that of the approved head.
   - The own diff is `git diff origin/main...<sha> -- . ':(exclude)docs/REGISTRY.yaml' ':(exclude)agent-working/agent-monitoring/data'`, hashed with sha256 over the raw bytes.
   - It also prints the file names changed between the approved head and headRefOid. The list is information only: shard and registry-only changes show up there but do not fail.
   - Without the flag the line reads `since-approved: not checked (no --approved-head)`. That is not a failure.
7. **stacked**: `gh pr list --base <headRefName> --state open --json number`. Fails if any PR is listed, and names them ("retarget first").
8. **body**: `pr_body_lint.find_attribution(body)` must be empty.
9. **owner-text**: the PR's files (`git diff --name-only origin/main...<head>`) filtered with `classify.is_governing_path`.
   - Never a failure. When the filter finds files, the verdict line adds `owner-text files: a, b; cite the owner's #1093 comment id in the merge ask`.
10. On READY, print `gh pr merge N --squash --match-head-commit <full headRefOid>`. Never run it.

## Decisions
- READY needs every failing-type check to pass: pr, head, ci, merge-tree, since-approved (when given), stacked and body. Ahead/behind and owner-text are information only.
- The script is a pre-merge check, not a gate. Nothing calls it automatically.
- `--json` is out (YAGNI); a later ticket can add it.

## Order
Own-diff helper and its CLI, then the checks one by one with tests, then the real run (AC2: #1118, merged, which must print NOT READY on pr; plus any open PR the slot allows), then close.

## Change to step 5
Ruling (agent-working-planner-u24, 12-14): merge-tree runs with `-c 'merge.registry-regen.driver=git merge-file %A %O %B'`, a plain text merge as GitHub does it; an empty driver cannot run and reports `docs/REGISTRY.yaml` as conflicted even where the text merges cleanly (#1124, #1125). Real text conflicts still fail. `verify_record.py` is unchanged; the planner files its ticket.
Tests add one scratch repo per case: a clean text merge of REGISTRY.yaml (READY) and a real conflict (NOT READY).
