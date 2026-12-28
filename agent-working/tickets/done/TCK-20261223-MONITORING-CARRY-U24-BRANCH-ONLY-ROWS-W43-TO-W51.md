---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51

## Title
Carry the closed-week monitoring rows that exist only on local u24 branches to main, together with the W52 close

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 20; src 0; layers 0

## Request Summary
A check by agent-working-planner-u24 on 2026-12-23 compared every local branch of the u24 repository with main 35be93cec, for weeks W43 to W51, by time, session, tool and sequence number. 19,834 distinct rows are on a local branch and not on main; 18,842 of them are tool rows. The largest holder is rpg-designer-ch07-review with 7,763 (commit a2e0843b2, never pushed); rpg-off-mode-trace-slot has 2,481 and testing-planner-v1-followups 1,023. TCK-20261223-MONITORING-RECLOSE-WEEKS-W48-TO-W50 did the same for four other branches.

## Scope
1. Copy the missing rows of the hook-written kinds (tools, manual_actions, context_over, reset_boundary, governing_edits, role_boundary) from the local branches into shards of the right week. The branches are only read.
2. Close W43 to W51 again, one week at a time, and W52 for the first time once it has ended.
3. For W52, include the rows of rpg-simq-nightly (62860e6c8, which holds 758ec1363 and 475c8a2d4).

## Out of Scope
Deleting any branch. The 633 working_log, 176 runs, 75 events and 9 gate_verdicts rows the check also listed: they may be older versions of rows main has, so list them and decide each kind separately. Rows on ubuntu.

## Acceptance Criteria
1. `week_close.py` exits 0 for each week, and no canonical file is edited by hand.
2. Every carried row is present exactly once, and no week's count of exact duplicates rises.
3. No row that was on main before is lost, except a run the close re-derives in place.
4. A second close of each week changes nothing.
5. The ticket has a table per week: rows before, added, after.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261223-MONITORING-RECLOSE-WEEKS-W48-TO-W50 (method), TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.

## Related Docs
docs/agent-monitoring/README.md ("Closing a finished week")

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/week_close.py (run only, not changed)

## Assumptions / Open Questions
- Recount before starting; branches move and some may have landed.
- The check looked at commits only, not at uncommitted shards in worktrees.
- Done with the W52 close so that one PR carries everything. Finish the store comparison (to 2026-12-29) before that close.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Reports for these weeks undercount several seats, most of all rpg-designer. Deleting a local branch would lose its rows for good.

## Approach
The method of the W48 to W50 re-close, on the u24 branches. No code change.

## Revert Path
Revert the commit.

## Implementation Notes
- Recounted on 2026-12-28 at main 44bb2e132, now with the unmerged branches on origin, the uncommitted shards in the worktrees and W52 included: 32,324 rows of the hook-written kinds were on no path to main. They were copied, whole rows compared, into one carrier shard per week and kind and folded by `week_close.py`. Branches and worktrees were only read.
- The ubuntu export for W52 (13,241 rows, branch agent-working-ubuntu-w52-rows a37e2cf21) is included in the W52 "before" number. The W52 close also exported this host's store (31,064 rows) and swept 2,082 rows from the main checkout.
- W43 to W51 were closed without the GitHub lookups: a closure is recorded only by the close of its own week or a later one, so those lookups can add nothing there, and each week would have read about 420 PRs. W52 was closed with them: 387 closure rows added.
- Not carried, by decision: of 912 runs, events, gate-verdict and working-log rows for W43 to W51 that exist only on branches, 800 belong to tickets main already has in that kind (other versions of the same closure). The other 112 belong to nine tickets that never landed: PERF-BUDGET-OVERRUN-TELEMETRY-SURFACING, PERF-KERNEL-VALIDATES-FLAGS-AFTER-STARTING-WORKERS, D80C-SIMQ-READS-THE-LOSSLESS-EVENT-FILE-OFFLINE, A-PURSUING-HOSTILE-WAKES-ITS-TARGET, V4-DIET-BREACH-EXAMPLES-NAME-THE-EATER, CODE-HEALTH-RATCHET-AFTER-ENGINE-OBSERVABILITY-BATCH, CHECKPOINT-RESTORE-DRAWS-STATELESS-RANDOMS-FROM-SEED-ZERO, GROUP-FORMATION-TICK-IS-NEVER-WRITTEN, TRACE-THE-SIX-LARGEST-CORE-PILLAR-DROPS-IN-THE-BAND-REDS. Their rows would claim closures that did not happen on main.
- W52 closure rows of branches that are still open (testing-todo-closes, rpg-planner-filings-2, testing-stale-expected-failures) come with their own PRs; the next close of W52 folds them.

Rows per week, without working-log shards (W50 and W51 fall or grow less because leftover shards held exact copies):

| week | before | carried | after |
|---|---|---|---|
| W43 | 14,493 | 1,598 | 16,091 |
| W44 | 16,260 | 4,872 | 21,132 |
| W45 | 5,130 | 2,675 | 7,805 |
| W46 | 14,109 | 2,315 | 16,424 |
| W47 | 21,281 | 6,486 | 27,767 |
| W48 | 10,213 | 1,270 | 11,483 |
| W49 | 14,457 | 2,440 | 16,897 |
| W50 | 17,971 | 993 | 17,696 |
| W51 | 20,257 | 2,092 | 22,011 |
| W52 | 43,752 | 7,583 | 84,838 |

## Test Summary
- Every row compared before and after: none is missing except 84 run rows whose duration the close worked out again; each has its successor. The 389 W52 working-log rows are in the CSV.
- A further close of all ten weeks exits 0 and changes no file.
- No carried row is there twice. 19 surplus tool rows in W52 are exact copies the hooks wrote into this host's store.
- 29 test files for the close, the shards, the store, the working log and the done-checker: 608 passed. `test_monitoring_anomaly_validator.py` was not run here (it loads the whole corpus and needs more than the 1 GB of a light run); CI runs it.

## Files Changed
- `agent-working/agent-monitoring/data/2026-W43` to `2026-W52`, `agent-working/tickets/working_log.csv`

## Completion Summary
W43 to W52 are closed with the rows that were only on branches, in worktrees, in this host's store and in the ubuntu export. The branches and worktrees no longer hold the only copy of a hook-written row of these weeks.
