---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN
phase: inprogress
date: 2026-12-24
tags: []
---

# Plan

The design is the ticket's section "Design ruling, 2026-12-24"; this plan adds nothing to it but item 4.

1. One value in data (`hazard_settings`, D = 1200 ticks) as a one-record catalog family like the other settings files; D > 0 is checked by its schema.
2. `EnvironmentService.calculate_hazard_drain` takes the tick and returns the difference of two floors of `tick index x rate`, rate = level x (1 + calamity) x 1.5 under MIASMA x max_hp / D. No new state.
3. Bible ch05, ENV-08, SPC-S16, divergences 2.30, 2.92 and 2.291, WORLD-029 and WORLD-060.
4. Added after the review (rpg-planner-ubuntu, yes, 2026-12-24): losses that share a tick. `apply.py`: hunger that takes the last point left by a hit or the land records STARVATION and the pending update no longer says alive. (A general rule in `patches.py` was tried and dropped: it hid writer faults from the hard-law monitor.) Bible ch01 Death Attribution, PROG-126.

Not touched: authored hazard levels, endurance, healing, the goal scorers.
