---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE
artifact_type: investigation
tags: []
---

# Investigation: TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE

Written at close (2026-12-14), from the runs' outputs; no plan file existed before the work.

## Question
Why do sandbox_world and unit_faction_tension (seed 42, 1000 ticks) lose all combat records in most offsets after #1123 (5f3a0d0f1; before: f2c89cdaf)?

## Steps and evidence (files in this folder)
1. combat_trace.out (4eb5b554): kept scorer records only. COMBAT records over k0..k8: before 7,5,5,5,7,5,5,6,5; after 0,4,0,0,0,0,0,5,2. Both keys identical. No sleep or collapse record on either side.
2. capture_summary.txt, mypy.out (5d4b6d28): 28 recorded reruns (2 shas x 2 keys x k1..k7), each ending in the kept run's end_state_hash (14/14 per side).
3. analyse.out (4ee96db5): no full-HP damaging hit lacks combat_initiated, so nothing is lost in emission.
4. analyse_hunt.out (0be8ab5f): every damaging hit, both sides, is town_council on wild_fauna with attacker hunger 40 or more: hunting.
5. analyse_offsets.out (a8aa117b): distinct trajectories and first differing ticks.

## Cause
In the lost runs no awake hungry town body ever has game within the hunt's reach (10 tiles).

## Not established
Which #1123 rule moves the first body at t56. Why e23 stays at its node after. k0 (lost) and k8 were not recorded.
