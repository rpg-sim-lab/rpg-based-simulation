---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-CLOSE-WEEK-W51
phase: done
date: 2026-12-22
tags: [agent-monitoring]
---

# TCK-20261222-MONITORING-CLOSE-WEEK-W51

## Title
Close the finished monitoring week 2026-W51: fold its per-batch shards into the canonical week files and the working log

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
files 330; src 0; layers 0

## Request Summary
Owner direction #1093 7933880250 (12-22): use the spare quota for parallel work on both hosts. lead-planner agreed with u24 that ubuntu's agent-working lane takes the 2026-W51 close-out. u24 checked W44-W50: nothing on main to re-close, so W51 is the only close-out. Only this session closes W51, and agent-working-implementer commits it.

## Scope
- Run `make agent-monitoring-close-week WEEK=2026-W51` once, from a branch off origin/main 588b845a1 (or later), and commit the result with this ticket ID in the subject.
- Keep the raw tool output in a file outside the repo and cite its path and line counts in Implementation Notes.

## Out of Scope
Any other week. Editing a shard or a canonical file by hand. Rows that land on main after the close: they are late shards for a later re-close.

## Acceptance Criteria
1. week_close.py exits 0 for 2026-W51 with no refusal, and no file is edited by hand.
2. Per-batch shard files under data/2026-W51/ are folded, and the canonical runs/events/tools files and working_log.csv hold their rows (counts before and after are stated).
3. `make agent-monitoring-main-integrity REF=<branch>` reports no new FAIL against origin/main.

## Related Tickets
TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/week_close.py (run only, not changed)

## Assumptions / Open Questions
Open origin branches still carrying W51 shard rows (checked 2026-12-22 against origin/main 588b845a1; branch and changed W51 file count):
- rpg-m1-power-bands-callers 8 (open PR #1203)
- testing-cells-spy-library 1
- rpg-ubuntu-r3a-hero-privilege-removals 8
- rpg-ubuntu-item8-stage-8b-guild-membership 2
- rpg-ubuntu-item8-kernel-spec 4
- rpg-cause-record 5
- lead-ubuntu-wind-down 7
- aw-run-cause-record 5 (superseded)
- aw-planner-ubuntu-wind-down 4
- aw-implementer-ubuntu-wind-down 5
- testing-planner-parking 6
- rpg-planner-town-defence-tickets 8
- evidence/r3a-simq-repin-kit 3
- aw-doc-citation-resolver 6
- rpg-band-reds-classification 4
- evidence/simq-held-rows-reanchor-kit 5
- evidence/corpus-guard-flip-kit 3

Rows from any of these that merge after the close arrive as late W51 shards and need a later re-close; the close does not wait for them. Some of the rows may already be on main through squash merges.

## Durable state, lifecycle and clocks
No new durable state. Existing monitoring files are folded by the existing tool.

## Problem
2026-W51 is a finished week, and it still holds about 324 per-batch shard files on main. The session-start hook reports the week as not closed.

## Approach
Run the existing close-week target once. No code change.

## Revert Path
Revert this ticket's PR. The shard files return and the canonical files lose the folded rows.

## Implementation Notes
- Branch aw-monitoring-week-close, cut from 3f2702dbf (on origin/main 588b845a1). Close commit 5d72ccb9e.
- Ran `make agent-monitoring-close-week WEEK=2026-W51` once; exit 0, no refusal, no hand edits. Output: /data/vboxuser/Work/aw-out/week_close_W51.out (21 lines).
- Shard files under data/2026-W51/: 329 before, 10 canonical files after (338 files changed in the commit, 15043 insertions, 14479 deletions).
- Canonical rows before: none (no runs/events/tools/gate_verdicts files for W51 existed). After: runs 84 (69 shards, 84 in, 84 out), events 813 (71 shards), tools 13876 (49 shards, 13362 in plus 514 swept from main-checkout rows), gate_verdicts 137 (66 shards). 0 exact duplicates dropped in the folds.
- working_log.csv: 69 shard files folded, 83 rows added (3306 -> 3389 lines).
- Closure integration: appended 33 rows, 7 not yet merged or read.
- main-integrity (report only, REF=HEAD): before the close commit 550 findings (/data/vboxuser/Work/aw-out/integrity_W51.out); after the close commit 292 findings (/data/vboxuser/Work/aw-out/integrity_W51_after.out). The reduction is from the folds; remaining findings are existing (e.g. duplicate event seq on old tickets).
- Also staged in the commit: the W52 aw-implementer-ubuntu-resume/wind-down/week-close tools shards.

## Test Summary
No code changed. week_close.py exit 0; integrity report-only 550 -> 292 findings. done_checker_static run below.

## Files Changed
agent-working/agent-monitoring/data/2026-W51/ (329 shard files removed, 10 canonical files written or updated), agent-working/agent-monitoring/data/2026-W52/ (three tools shards), agent-working/tickets/working_log.csv (+83 rows).

## Completion Summary
2026-W51 closed: shards folded into canonical files and the working log. Late W51 shards from the open branches listed above need a later re-close.
