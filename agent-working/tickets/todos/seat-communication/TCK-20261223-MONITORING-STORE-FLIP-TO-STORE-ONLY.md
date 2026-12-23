---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY
phase: open
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY

## Title
R7 last step: hook-written monitoring rows go only to the host store

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Last step of R7 (owner #1093 7884291197, retirement contract). TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD builds the export, the readers and the week close with `MODE` still `both`; this ticket sets `MODE = "store"`. Split 2026-12-23 by agent-working-planner-u24, because the seven-day comparison and the owner's answer on delete protection cannot exist before 2026-12-29 and the code can merge earlier.

## Scope
Set `MODE = "store"` in `tools/agent-monitoring/monitoring_store.py` and change the tests that pin the mode. Record the comparison result of both hosts.

## Out of Scope
Pruning the store. CLAUDE.md wording (TCK-20261220-CLAUDE-MD-RETIRE-WORDING). `src/` readers.

## Acceptance Criteria
1. Seven days of parallel run on u24 (from 2026-12-22T14:57:00Z) and on Ubuntu (from 2026-12-22T15:04:31Z), compare output recorded per host. Every `git_only` batch is mapped to its worktree and the time that worktree first had 8858107a3; no difference stays unexplained.
2. Before `MODE` changes, every kind in `MOVED_KINDS` is proven: at least one row written by a real session with the store code, on each host, and the comparison shows the git row and the store row equal. This names `precompact` and `role_boundary`, which had no such row on 2026-12-23 (testing-planner's precompact rows, last 06:08Z, predate its merge of the store code at 07:01Z). Zero rows on both sides is not proof. A kind that is still unproven is taken out of `MOVED_KINDS`, so it stays in git, and the record says so.
3. The owner has decided the delete protection for the store path, and it is in place, before the flip.
4. A clone that does not outlive its session (a cloud session) still writes git shards after the flip, shown by a test.
5. After the flip, on each host: one real session's rows are in `only/`, none of the moved kinds is new in git, and the next week close exports them.
6. `docs/agent-monitoring/README.md` names the seat that closes the week on each host (ubuntu: agent-working-planner, decided by the ubuntu lead 2026-12-23; u24: agent-working-planner-u24, committed by its implementer) and says what a missed close means: the rows wait in that host's store, SessionStart names the week, and a later close exports them.
7. Before `MODE` changes, the `MemoryError` of host job q336 (b10915ea2, 117 test files in one process, stopped at 47%) is either explained, or shown not to come from the store code: the same file list in one process under the same memory cap, once at the merge base of b10915ea2 with main and once at the flip's head, with peak memory of both recorded. The split run q341 passing (3021) does not settle it. The job goes through the host queue.

## Related Tickets
TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD (first), TCK-20261220-MONITORING-ROWS-OUT-OF-GIT, TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
The plan of TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.

## Related Code Areas
tools/agent-monitoring/monitoring_store.py, tests/tools/

## Assumptions / Open Questions
Owner item, open: `rm` in the store path runs without a question today. Asked with the CLAUDE.md and settings diff about 2026-12-29.
Comparison readings so far (2026-12-23):
- Ubuntu 07:09Z, as reported by its agent-working-planner through the leads, not rerun here: store_only 0 in every kind; 144 git_only rows in three branches, 88 from a worktree without the store code and 56 older than their branch's first store row. precompact and role_boundary: no rows on either side, so unproven there.
- u24 07:20Z, rc 1, store_only 0 in every kind, no defect. Each git_only tools row is older than its batch's first store row, except two of rpg-simq-nightly (07:03:14Z, 07:03:16Z): that worktree aborted its merge of main at 07:03:13Z and ran the old code until it merged again at 07:03:29Z. The other kinds' git_only rows are all older than the store code in their worktree.
- u24 about 08:00Z, rc 1, store_only 0 in every kind, no defect. 24 differing files on 8 branches; in each, the newest git_only row is older than the time that worktree's HEAD first held 8858107a3 (read from its reflog; closest gap 4 s).
- Ubuntu 11:06Z on 856a1755d, as reported through the leads, not rerun here: exit 1, store_only 123, all on a local branch no worktree had checked out (45ccaf2c9), so not lost. Proven there: tools, manual_actions, context_over, reset_boundary, governing_edits. Not proven: precompact, role_boundary. The final readings use the tool with TCK-20261223-STORE-COMPARE-READS-ROWS-ON-BRANCHES-THAT-ARE-NOT-CHECKED-OUT.
- Limit of both readings: W52 already has folded files for five kinds, so a row the store lost that is only in a folded file would not show. The final record states or closes this gap.
- Criteria 2 (tightened) and 7 were added 2026-12-23 by agent-working-planner-u24 after a question from lead-planner-u24. Before that, criterion 2 let a kind pass by being named as unproven.

## Durable state, lifecycle and clocks
Rows live in the host store per week and kind; exported to git at the week close; not pruned here.

## Problem
Every session still commits hook-written rows in per-branch shards, and rows on unmerged branches are stranded.

## Approach
Flip one flag once the comparison is clean and the owner has answered.

## Revert Path
Set `MODE` back to `both`, run the export for all weeks, commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
