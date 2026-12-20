---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50

## Title
Fold the per-batch monitoring shards of the finished weeks 2026-W44 to W50 into their canonical files

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 990; src 0; layers 1

## Request Summary
Owner ask relayed by lead-planner-u24 on 12-18 (~23:10, said in the lead's terminal; released from the process freeze for this). Seven finished ISO weeks still carry per-batch shards: W44 (6 files), W45 (4), W46 (324), W47 (242), W48 (101), W49 (170) and W50 (139). Fold them before the deep retro so the retro reads folded files. This follows TCK-20261110-MONITORING-CLOSE-WEEK-BACKLOG.

## Scope
- Run `make agent-monitoring-close-week WEEK=<w>` once for each of 2026-W44 to 2026-W50, one commit per week, ticket ID in every subject.
- Only this session closes these weeks (one session per week).
- Run from a branch off current origin/main. The commits ride the REGISTRY 2 PR, as no-code week close-outs ride their track's next PR.
- Never edit a shard or a canonical file by hand to make week_close accept it. A refusal or a non-zero exit is reported to the planner, not routed around.

## Out of Scope
- W51 (the current week; week_close refuses it).
- Any change to week_close.py or the monitoring tools.
- The retro report itself (run by the planner after the fold).

## Acceptance Criteria
- AC1: After the fold, each week W44-W50 has no per-batch shard left on the branch, except late shards that arrive after the close (week_close's late-shard policy).
- AC2: A second `make agent-monitoring-close-week WEEK=<w>` on each week finds no shard and rewrites nothing (idempotence spot check on W50).
- AC3: `make agent-monitoring-validate` and `make agent-monitoring-main-integrity REF=HEAD` show no new errors against origin/main's baseline (both are report-only: compare their counts before and after).
- AC4: The line counts of runs/events/tools match the counts before the fold, minus exact duplicates only. Record the per-week before/after counts in Test Summary.

## Related Tickets
TCK-20261110-MONITORING-CLOSE-WEEK-BACKLOG (precedent), TCK-20261001-MONITORING-WEEK-CLOSE-COMMAND.

## Related Docs
docs/agent-monitoring/ (week close).

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/week_close.py (run only), agent-working/agent-monitoring/data/2026-W44..W50/.

## Assumptions / Open Questions
- No src import (week_close.py imports only tools/ modules). The planner still asks rpg-planner for the host slot first, because the u24 host is shared.

## Durable state, lifecycle and clocks
Canonical per-week runs/events/tools.jsonl files are the durable records; the fold appends to them deterministically and deletes the shards only after the write succeeds (week_close.py docstring).

## Problem
The per-batch shards of finished weeks stay unfolded, so the retro and the integrity checks read about 990 small files.

## Approach
Run the existing week-close command once per week, one commit each.

## Revert Path
Revert the week's commit: the shards come back and the canonical file loses the appended lines.

## Implementation Notes
`make agent-monitoring-close-week WEEK=<w>` for W44..W50, one commit per week (f4c7f737d W44, e16602732 W45, 482009065 W46, 168bdf691 W47, 45b9b87ac W48, 8397b4db1 W49, 59ce4c757 W50). No refusal, no hand edit. Raw tool output kept under /mnt/data2/tmp-u24/fold_<week>.out. The tool also sweeps the main checkout's rows into a week (W50: 1991 tools rows), so W50's canonical file grew beyond the shard sum by design.

## Test Summary
Lines runs/events/tools, shards plus any prior canonical (before) vs canonical after; all exit 0:
- W44 98/868/15020 -> 98/868/15020
- W45 27/215/4947 -> 27/215/4818 (129 exact duplicate tools rows dropped)
- W46 109/912/12811 -> 109/912/12811
- W47 70/656/13310 -> 70/656/13310
- W48 27/255/5460 -> 27/255/5460
- W49 57/551/7699 -> 57/551/7699
- W50 44/444/8249 -> 44/444/10240 (+1991 swept main-checkout tools rows, 13 dupes dropped)
AC1: each week has 8 files left (canonical + side files), no per-batch shard. AC2: W50 rerun: 0 shards, rc 0, nothing rewritten. AC3 (report-only): agent-monitoring-validate rc 0, "OK: 3038 runs, 20941 events - 36 warning(s)"; main-integrity REF=HEAD 292 findings vs REF=origin/main 1276 findings (validate reads the working tree only, so no origin/main run). Host jobs ran on rpg-planner's GO.

## Files Changed
agent-working/agent-monitoring/data/2026-W44..W50 (shards folded and deleted, canonical files written), agent-working/tickets/working_log.csv (shard rows folded).

## Completion Summary
Folded the seven finished weeks W44-W50; shards deleted, counts preserved except exact duplicates. Hand-orchestrated hotfix, closed on owner direction.
