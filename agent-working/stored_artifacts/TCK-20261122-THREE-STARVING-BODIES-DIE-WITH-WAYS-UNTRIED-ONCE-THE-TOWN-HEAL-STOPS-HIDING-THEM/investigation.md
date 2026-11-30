---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM
artifact_type: investigation
tags: []
---

# Investigation (written at close, 2026-11-30)

No cause was read. This ticket closes because all three rows, frontier_living_world s45 e5, crowded_frontier s45 e30 and frontier_living_world s42 e30 did not appear in the two same-SHA gate runs on a6500f95e; it is not an investigation of why they once appeared.

- Evidence: rpg-designer's final K4/K5 read (.claude/handover/drafts/rpg-designer-k4-k5-final-read.md, sha256 5cd36047) and rpg-planner's gate read (/mnt/data2/rpg-measure/post_3b_gate/post_3b_gate_read.md, sha256 61b38d8a). EXECUTED: the verdict lines and checkout refs of the two same-SHA runs, both 'green pass=108 fail=0 drift=0 unstable=0 stale=280 no-data=0'. Confirmed per cell by the 18 gate docs of the two runs (#715 7269352202, the ubuntu lead, executed): V3 = 0 violations in 15 of 15 cells in both runs (108 = 7 validity rows x 15 cells + V7 x 3 worlds, as counted).
- Its scoped known entry (rpg_gate_known.yaml, three cases) is removed in the same change; the owning ticket may not be in done/ while an entry names it (tests/unit/tools/test_known_reds.py). The ticket reopens if a row returns.
- Limits: NOT FIXED and no change is credited. The cause of the original rows was never read. Not attributed: the worlds fork at tick 2, and #1025, #1026, #1027, 3b (#1024) and others lie between the runs that showed the rows and a6500f95e. stale=280: outcome and balance rows were not judged. The 18 gate docs of the two runs are equal as parsed JSON (#715 7269352202, the ubuntu lead, executed); final hashes were not compared. CF/46 e25 and CF/45 e30 were already absent at 937a8af59 (designer addendum 4189fe35), so 3b did not remove them. Attribution: none. The row may return on a different head: its known entry is removed in this change, so a returning V3 fail reads UNOWNED and the gate goes red.
