---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-STORE-COMPARE-READS-ROWS-ON-BRANCHES-THAT-ARE-NOT-CHECKED-OUT
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-STORE-COMPARE-READS-ROWS-ON-BRANCHES-THAT-ARE-NOT-CHECKED-OUT

## Title
The store comparison calls a row missing from git when it is committed on a branch no worktree has checked out

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Finding of agent-working-planner (ubuntu), relayed by the leads on 2026-12-23, its numbers not rerun here. Its reading of 11:06Z on 856a1755d gave exit 1 and store_only 123 (tools 118, manual_actions 3, context_over 1, reset_boundary 1). All 123 rows are committed on `rpg-ubuntu-guild-join-outweighs-visit` (45ccaf2c9); the worktree had since switched branch. Checked in the code by agent-working-planner-u24: `compare` takes the git side only from files in the clone's worktrees. The comparison is the proof for TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY, so a false difference has to go before the final readings of about 2026-12-29.

## Scope
1. `tools/agent-monitoring/monitoring_store_compare.py`: for store rows still missing after the worktrees and the folded file are read, also read the same file, and the week's folded `<kind>.jsonl`, from the refs of the clone (`refs/heads`, `refs/remotes`). A row found there counts as present in git.
2. The output names those rows apart: file, count and one ref that holds them. They do not make the exit code 1. A row on no ref still does.
3. The refs are read only for files with a missing row, in a few git processes and not one per ref: u24 has 895 local branches.
4. `docs/agent-monitoring/README.md`, "Host store for hook-written rows": say this in one or two sentences.
5. Ride-alongs, text only: the flip ticket as it is on the planner's branch (criteria 2 and 7); in `docs/guides/cross_session_messages.md`, "Headless workers", the sentence that auto mode honouring the allow line is not yet tested becomes: tested 2026-12-23, `start` ran without a prompt; that start was refused by the tool's own check, so no worker ran.

## Out of Scope
`git_only` rows. The mode. Reading reflogs, stashes or unreachable commits.

## Acceptance Criteria
1. Test: a row written to both sides and committed on a branch, whose worktree then switches to another branch, is not `store_only`; it is listed apart with its ref, and the command exits 0.
2. Test: a store row on no ref and in no worktree is still `store_only` and the command exits 1.
3. Test: a row held twice in the store and once on the branch leaves one `store_only` row (duplicates stay counted).
4. The existing compare tests pass unchanged.
5. One real run on u24 with `--since 2026-12-22T14:57:00Z`: output and wall time in the Test Summary.

## Related Tickets
TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY, TCK-20261220-MONITORING-ROWS-OUT-OF-GIT, TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/monitoring_store_compare.py, tests/tools/test_monitoring_store.py

## Assumptions / Open Questions
A squash-merged branch that was deleted leaves its rows on `origin/main`, which `refs/remotes` covers after a fetch. The tool does not fetch.

## Durable state, lifecycle and clocks
N/A: a read-only report.

## Problem
A worktree that switches branch takes its committed rows out of the comparison (`tools/agent-monitoring/monitoring_store_compare.py:145`, before this fix), so rows that are safe in git are reported as lost from git.

## Approach
Look for the missing rows on the clone's refs before calling them missing.

## Revert Path
Revert the commit. The readings then need a hand check against the branches.

## Implementation Notes
`rows_on_refs` runs only for store rows still missing: `for-each-ref`, one `cat-file --batch-check` and one `cat-file --batch` over `refs/heads` and `refs/remotes`, for the file and the week's `<kind>.jsonl`. Found rows are added to the git side and listed per file and ref.

## Test Summary
`rpg_light.sh` on `test_monitoring_store.py`, `test_monitoring_store_only.py` and the paths guard: 61 passed. The first is the only test file naming `monitoring_store_compare`.

Planner review of 741b17434 found a double count: a row committed on a checked-out branch was read from the checkout and again from its ref. Fixed (the checkouts count as one copy among the refs) with a test that keeps `store_only` at 1 before and after the commit.

Real run on u24 after the fix, `--since 2026-12-22T14:57:00Z`, wall 19.7 s on a loaded host (load 9) and 1.6 s on the next run, exit 1: store_only 0 in every kind; 50 rows listed as "in git only on a ref" (tools 45, manual_actions 2, context_over 1, reset_boundary 2, all `refs/heads/rpg-planner-filings-after-1225`). The exit 1 is from git_only rows (tools 2164, manual_actions 12, context_over 12, precompact 7, reset_boundary 37, role_boundary 1, governing_edits 12), which are out of scope and were not analysed here.

## Files Changed
tools/agent-monitoring/monitoring_store_compare.py, tests/tools/test_monitoring_store.py, docs/agent-monitoring/README.md, docs/guides/cross_session_messages.md, the flip ticket, this ticket.

## Completion Summary
A store row committed only on a branch that no worktree has checked out now counts as in git and is listed with its ref.
