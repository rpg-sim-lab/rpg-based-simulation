---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261103-TWO-UNOWNED-V3-STARVATIONS-APPEARED-ON-MAIN-WITH-THE-RETREAT-FIX
artifact_type: investigation
tags: []
---

# Investigation (written at close, 2026-11-30)

No cause was read. This ticket closes because K4's two rows, crowded_frontier s42 e30 (t2211) and s45 e37 (t2338) did not appear in the two same-SHA gate runs on a6500f95e; it is not an investigation of why they once appeared.

- Evidence: rpg-designer's final K4/K5 read (.claude/handover/drafts/rpg-designer-k4-k5-final-read.md, sha256 5cd36047) and rpg-planner's gate read (/mnt/data2/rpg-measure/post_3b_gate/post_3b_gate_read.md, sha256 61b38d8a). EXECUTED: the verdict lines and checkout refs of the two same-SHA runs, both 'green pass=108 fail=0 drift=0 unstable=0 stale=280 no-data=0'. INFERRED from the counts, not read per cell: 108 = 7 validity rows x 15 cells + V7 x 3 worlds, so V3 passed in 15 of 15 cells with 0 violations in both runs.
- The capacity-parity half stays with TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED (a closed ticket) and is untouched. Scope items 1-3 (the traces and the FED test) were not done because the rows no longer appear; scope item 4 (who reads the gate issue after a merge) is kept by rpg-planner: it reads the gate report after each RPG merge; the pre-merge-check question stays with testing-planner and the owner.
- Limits: NOT FIXED and no change is credited. The cause of the original rows was never read. Not attributed: the worlds fork at tick 2, and #1025, #1026, #1027, 3b (#1024) and others lie between the runs that showed the rows and a6500f95e. stale=280: outcome and balance rows were not judged. Per-cell final hashes were not compared. The row may return on a different head: it has no known entry, so a returning V3 fail reads UNOWNED and turns the gate red.
