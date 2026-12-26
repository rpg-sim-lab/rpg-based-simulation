---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM
artifact_type: investigation
date: 2026-12-25
tags: []
---

# Investigation: the gatherer that lost its progress

Written after the close, 2026-12-25: this ticket was closed inside the #1365 batch with no artifacts folder. This file records what happened; nothing here was written before the work.

- Filed 2026-12-01 from rpg-designer's strip diagnostics: a gatherer carrying an item lost its progress at ticks that are multiples of 20 (run output under /mnt/data2/rpg-measure/act_strip/diag_reds/).
- The cause (the strategic pass's town fallback writing an interaction reset) was read in the source at filing.
- The read-only per-phase capture in Scope item 1 was not run. The cause rests on the test in test_plan.md: red on main 859499e69's src, green once the fallback is removed (job q576).
