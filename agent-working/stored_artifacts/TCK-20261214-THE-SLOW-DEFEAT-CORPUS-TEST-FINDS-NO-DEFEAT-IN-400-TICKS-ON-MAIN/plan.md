---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN
phase: done
date: 2026-12-16
tags: []
---

# Plan: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN

Written at close (2026-12-16): this plan is the as-run plan of the ticket, recorded after the work.

1. Date it (q33, done earlier): the slow test alone before and after #1123.
2. Re-run on main after the held-pursuit PR (q60), then trace why no DEFEAT happens in 400 ticks of seed 45 (q61) and take the window data to t1200 for seeds 42-46.
3. Decide window/seed against defect: the data showed a window/seed premise problem. rpg-planner ruled the test change (owner #1045 7580614369) and rpg-designer ruled a seed sweep 42-46 at window 400 (2026-12-15, amending 1d139b12 for this test only).
4. Implement the sweep with record asserts and a per-seed failure message, delete the known-red entry, check it (q63), PR #1143.
5. Step 4 of the ticket (the slow-lane rule) is already in force (owner #1093 7709730784).
