---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND
phase: done
date: 2026-12-13
tags: [delivery, process-improvement]
---

# TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND

## Title
One script checks a PR is ready to merge and prints one verdict and the pinned merge command

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 3; src 0; layers 0

## Request Summary
Item 3 of the direction, first chore: the planner and lead each repeat about six commands per merge. Order (agent-working-planner-u24): 1 SEAT-COST measurement, 2 CONTEXT-SIZE check, 3 CARDS, 4 MERGE-READINESS, 5 REGISTRY-RESYNC, then router part B.
Owner direction #1093 7665933516 (2026-12-13; threshold 250k per #1093 7665975124), relayed by lead-planner-u24. Survey by an Explore subagent on origin/main dc6ff05c2. Filed by agent-working-planner-u24 on 2026-12-13.

## Scope
`tools/delivery/merge_ready.py --pr N [--approved-head SHA]` prints one line per check and a final verdict READY or NOT READY. The checks:
1. The PR head matches the branch tip.
2. Every check-run on the head has completed, with no failure (reuse pr_status.py).
3. A driverless merge-tree against origin/main shows no conflicts, and conflicted paths are listed (reuse verify_record.merge_tree_line).
4. With `--approved-head`: the PR's diff against main, excluding docs/REGISTRY.yaml and agent-working/agent-monitoring/data, is byte-identical to the approved head's diff (a sha256 of each).
5. Open PRs are based on the branch (stacked).
6. On READY it prints `gh pr merge N --squash --match-head-commit <head>` and does not run it.
It is read-only; it only fetches.

## Out of Scope
- Running the merge.
- The resync itself (REGISTRY-RESYNC ticket).

## Acceptance Criteria
1. Tests with fake gh/git outputs cover each check, both READY and NOT READY, and the printed command uses the full head sha.
2. A real run on a merged PR is shown in the ticket.
3. Run the tests for tools/delivery, ruff and mypy.

## Related Tickets
- TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK (verify_record.py, the base)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md
- docs/agent-monitoring/ (README, schema.md)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/delivery/verify_record.py, tools/delivery/pr_status.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: agent tooling only; no simulation state.

## Problem
Each merge costs several manual checks and messages between seats.

## Approach
One read-only script built from verify_record and pr_status. Plan by agent-working-planner-u24 (owner go 12-13 21:10 via the lead, #1093): staging_artifacts plan.md and test_plan.md. The lead's checklist adds three checks to Scope: ahead/behind (information only), no session URL in the body (`pr_body_lint.find_attribution`), and owner-text files touched (`classify.is_governing_path`; information only, named in the verdict line). The script also gets an `--own-diff-hash BASE HEAD` mode, which the REGISTRY-RESYNC ticket reuses.

## Revert Path
Revert the PR.

## Implementation Notes
- `tools/delivery/merge_ready.py` follows plan.md. Details chosen inside the plan:
  - `run_bytes_exact` is the runner: pr_status's default decodes with newline translation, so the own-diff hash would not be over raw bytes.
  - The own diff adds `--full-index` (full blob ids), so the hash does not depend on git's abbreviation length.
  - A failed `git fetch` fails merge-tree and since-approved instead of comparing with an old origin/main. A merged PR whose branch is deleted therefore shows NOT CHECKED lines.
- Ruling (agent-working-planner-u24, 12-14): merge-tree runs with `-c 'merge.registry-regen.driver=git merge-file %A %O %B'`, a plain text merge as GitHub does it; an empty driver cannot run and reports `docs/REGISTRY.yaml` as conflicted even where the text merges cleanly (#1124, #1125). Real text conflicts still fail. `verify_record.py` is unchanged; the planner files its ticket.
- Own-diff pathspecs are anchored at the repository root (`:(top)`), so the hash does not depend on the folder the script runs from (review 1126#7689948838).
- Known limit: if main and the branch touch the same file and main is then merged in, since-approved reports CHANGED with no own edit (blob ids and context lines shift). It fails closed.

## Test Summary
- Tests: run on GitHub CI (owner #1093 7678196033), not locally. CI GREEN at 587dbd998 (24 contexts, none failing), including `tests/tools/test_delivery_merge_ready.py`.
- Planner review: CHANGES REQUESTED 1126#7689948838, APPROVE 1126#7690286385.
- Local: ruff clean and no mypy error in `merge_ready.py` (mypy 2.4.1; the imported pr_status.py and verify_record.py show errors of their own).
- AC2, real run `python3 -B tools/delivery/merge_ready.py --pr 1118` (rc 1):

```
pr: FAIL - #1118 MERGED, draft=False, base=main
head: FAIL - PR head 3398a46ae8e2ad6432ed6d2f3ecd3298dbe4cff5, origin/agent-working-seat-cost-measurement is (absent)
ci: PASS - GREEN: all checks completed successfully against 3398a46ae8e2ad6432ed6d2f3ecd3298dbe4cff5; 24 context(s) examined, none failing
ahead-behind: INFO - NOT CHECKED: 'git fetch -q origin main agent-working-seat-cost-measurement' failed (exit 128): fatal: couldn't find remote ref agent-working-seat-cost-measurement
merge-tree: FAIL - NOT CHECKED: (same fetch failure)
since-approved: INFO - not checked (no --approved-head)
stacked: PASS - no open PR is based on agent-working-seat-cost-measurement
body: PASS - no attribution trailer or session URL
owner-text: INFO - NOT CHECKED: (same fetch failure)
VERDICT: NOT READY (pr, head, merge-tree)
```

- Open PR #1124 (rc 1): pr, head, ci, stacked and body PASS; merge-tree FAIL on `docs/REGISTRY.yaml` (the run before the ruling above); owner-text named `.github/workflows/rpg-stage.yml`.


## Files Changed
- `tools/delivery/merge_ready.py` (new)
- `tests/tools/test_delivery_merge_ready.py` (new)


## Completion Summary
`tools/delivery/merge_ready.py` prints one line per check, one verdict and the pinned `gh pr merge` command, and never runs it. `--own-diff-hash BASE HEAD` is ready for REGISTRY-RESYNC.

Draft line for `docs/guides/delivery_process.md` "PR Lifecycle" (not applied; the page's wording belongs to the ubuntu agent-working-planner):
> Before asking for a merge, run `python3 -B tools/delivery/merge_ready.py --pr <N> --approved-head <reviewed sha>` and give the merge command it prints only on `VERDICT: READY`. A merge stays the owner's decision.

Docs search (`docs_search.py`, both new files): no doc required or candidate.

`verify_record.merge_tree_line` still reports the false `docs/REGISTRY.yaml` conflict; the planner files that ticket.
