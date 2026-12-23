---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-RECLOSE-WEEKS-W48-TO-W50
phase: done
date: 2026-12-23
tags: [agent-monitoring]
---

# TCK-20261223-MONITORING-RECLOSE-WEEKS-W48-TO-W50

## Title
Carry the monitoring rows left on four old branches and close weeks 2026-W48, W49 and W50 again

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
files 15; src 0; layers 0

## Request Summary
Before the lead asks the owner about deleting old branches, their monitoring rows must be on main. A check on 2026-12-23 found 1338 rows on four branches that main lacks. lead-planner asked for one no-code PR that carries them and closes W48, W49 and W50 again, with rows before, added and after, and duplicates before and after, per week.

## Scope
- Copy the missing rows (all but one, see Implementation Notes) of testing-planner-parking (W50), rpg-ubuntu-hash-cadence-ticket (W48, W49), aw-planner-ubuntu-wind-down (W52) and lead-ubuntu-wind-down (W52) into this branch as shards. The branches are only read.
- Run `make agent-monitoring-close-week` once for each of 2026-W48, 2026-W49 and 2026-W50. The W52 rows stay as shards, because that week has not ended.

## Out of Scope
Deleting any branch. Other content of those branches (tickets, handover bundles, `agent-working/lead/deferred_backlog.md`). Rows of W48 to W50 on any other branch.

## Acceptance Criteria
1. week_close.py exits 0 for each of the three weeks and no canonical file is edited by hand.
2. Every carried row is present exactly once, and the exact-duplicate count of no week rises.
3. No row that was on main before is lost, except a run rewritten in place by the close's duration re-derivation.
4. A second close of each week changes nothing.

## Related Tickets
TCK-20261222-MONITORING-RECLOSE-WEEK-W51, TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50

## Related Docs
docs/agent-monitoring/README.md ("Closing a finished week")

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/week_close.py (run only, not changed)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new durable state. Existing monitoring files are folded by the existing tool.

## Problem
1338 monitoring rows exist only on four old branches, one of them never pushed. Deleting the branches would lose them.

## Approach
Copy the missing rows in as ordinary shards, then run the existing close target once per finished week. No code change.

## Revert Path
Revert this ticket's PR; the added rows leave the canonical files.

## Implementation Notes
Compared with origin/main c43df02e0. Rows are counted over all jsonl kinds of the week; a duplicate is an exact line repeated in the same kind.

| week | rows before | added | after | duplicates before | duplicates after |
|---|---|---|---|---|---|
| 2026-W48 | 10013 | 200 | 10213 | 0 | 0 |
| 2026-W49 | 13834 | 623 | 14457 | 0 | 0 |
| 2026-W50 | 16245 | 457 | 16702 | 1 | 1 |
| 2026-W52 (shards, not closed; counted in the worktree with this seat's unfinished rows) | 7047 | 57 | 7104 | 2 | 2 |

- 1337 rows carried: W48 tools 200; W49 tools 621, role_boundary 2; W50 tools 450, events 2, governing_edits 2, reset_boundary 2, manual_actions 1; W52 tools 57 (7 aw-planner-ubuntu-wind-down, 13 aw-run-cause-record, 37 lead-ubuntu-wind-down, whose shard was main.tools.jsonl on its branch and is renamed here).
- 1 of the 1338 rows was left out on purpose: testing-planner's Review event for TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL (PR #1116, comment 7664704208, 2026-12-13T03:20:57Z). Main already has a Review event with the same run, execution and seq 12, for comment 7664058596; carrying the second would duplicate that key. The review itself stays on the PR.
- The close rewrote one W50 run in place: TCK-20261213-THE-FOURTEEN-V9-GATE-CELLS-ARE-OWNED-BY-THEIR-HUNGER-TICKET, duration unknown to 1126 s.
- A first attempt was discarded: the second closes were started while the first still ran. The three weeks were restored from main, checked equal, and closed again one at a time. The numbers above are from that run.
- The 37 lead rows are also in the main checkout's untracked main.tools.jsonl. If that file lands too, the W52 close drops the exact duplicates.
- Handover bundle in aw-planner-ubuntu-wind-down (b2c996414): agent-working-planner on ubuntu needs nothing in it. 115 of its 117 files are byte-identical to live files on this host; the others are the manifest and an older version of this seat's note. lead-planner-u24 reports that u24 does not need it (relayed by lead-planner, 2026-12-23).
- Raw output: /data/vboxuser/Work/aw-out/week_reclose_W48.out, W49, W50 and the matching _second.out files.

## Test Summary
No code changed. week_close.py exit 0 for each week; the second close of each week exit 0 with identical file hashes. A before/after comparison found every carried row exactly once, no rise in duplicates, and no lost row except the re-derived run.

## Files Changed
agent-working/agent-monitoring/data/2026-W48/ (tools), 2026-W49/ (tools, role_boundary), 2026-W50/ (tools, events, runs, governing_edits, reset_boundary, manual_actions), 2026-W52/ (three carried shards and this seat's rows).

## Completion Summary
1337 rows that existed only on four old branches are on this branch, and weeks 2026-W48, W49 and W50 are closed again. No branch was deleted.
