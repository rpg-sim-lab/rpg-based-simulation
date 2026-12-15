---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE
phase: inprogress
date: 2026-12-15
tags: [simulation-quality, combat]
---

# Investigation: the five cells

Written at start; the findings are added at close. Known before the run: #1139's q44 arms (b63b86b11 against b18564299) kept only the scored events, no killers, so a fresh paired run with raw events is needed. The merge commit differs from b63b86b11 in 6 refactor src files (+37/-75); the parent of the merge has the same src/ and data/ as q44's base. Reuse of the q44 arms is decided by the kit's validity check (A), not assumed.

## Result (q58, trace_cells_v1, sha256 8a3344ab…; merge 9e5e06b1d against parent 62efea1f8; outputs /mnt/data2/rpg-measure/trace-cells/trace_cells_v1/analysis.out; written at close)
Checks: (A) the fresh scored events equal q44's audit1 scored events on all 6 arms, so q44's arms are valid for these cells (q44 head b63b86b11 = merge up to 6 refactor files; q44 base b18564299 = parent in src/data). ticks_snapped equals ticks on every run (500/1000/200), so one refine per tick, no duplicates. Merge-arm wakes 18 / 62 / 58 (parent 0), await_calls 148 / 221 / 179, waits taken 0 / 2 / 1, spy errors 0. Evidence label: executed.
Common mechanism: the first diverging body in every cell is a held pursuit released by the cadence wake and re-decided (INTERCEPTING -> PURSUE/BRACKETING, or INTERCEPT -> ATTACK). AWAIT_QUARRY was taken 0 / 2 / 1 times in total, STALEMATE_BREAK reason never appears at the first divergence; stale_ticks reaches 7 on body 15 (urban s123) at t96.
Per cell (parent -> merge):
1. urban s123 500t COMBAT .215 -> .180 (8 offsets: head lower in 6 of 8, .157-.227 against .197-.248): partly traced. First differing body state t46: body 5 woken t45, INTERCEPTING -> PURSUE; body 14 woken t46 attacks 18 at t47 (raw events first differ at index 237, t47); body 13 woken t47 (BRACKETING); body 15 woken t95 (stale_ticks 7 against 1). Kills 10 -> 9, combat_resolved 13 -> 10, combat_initiated 16 -> 15; alive at end 19 -> 20 of 30. The parent's serial killer 15 (5 kills) dies at t225 by 9 in the merge; kills are spread over 17 (5), 9 (3), 16 (1). Why the 8-offset mean is lower in 6 of 8 offsets is untraced (the offset runs have no raw events).
2. urban s123 500t PROGRESSION 1.16 -> .75 (already OUT on base; head lower in 7 of 8 offsets): traced to the same chain. xp_granted 27 -> 20 and level_up 5 -> 2: in the parent body 15 collects 8 xp events and levels up at t137; in the merge 15 has 2 xp events and no level-up, and the kills spread over three killers (level-ups at t297 and t382 only).
3. urban s42 1000t ECONOMY .389 -> .345 (head lower in 8 of 8 offsets, .313-.39; base is one flat observation .389): partly traced. In the parent, bodies 16 and 14 hold ENTITY_MOVE for 995 and 993 of 1000 ticks (the lock lasts the whole run); the first diverging body is 20 at t11 (woken t10, BRACKETING). In the merge 16 attacks for 550 ticks and kills 12 (18 at t47, 20 at t138, then every 50-80 ticks); 14 kills 4; kills 5 -> 20 and alive at end 25 -> 10 of 30. The parent's four shop/trade events (bodies 23, 1, 4, 3 at t658-888): 23 (t436) and 3 (t623) are dead in the merge before then; 1 and 4 live and do not trade (untraced).
4. urban s42 1000t SURVIVAL no-data at off0 (below min_events 3: meal_eaten 9 -> 2; head: 2 of 8 offsets no-data, 5 scored .004-.009 against base .0097): partly traced. The parent's meal eaters (11, 10, 9, 21, 22, 29, 28, 13, 23 at t640-928): 9, 21, 23 are dead before t640 and 13 and 11 die at t679 and t693; why the surviving eaters eat less is untraced.
5. crowded s123 200t COMBAT .40 -> .46 (head higher in 6 of 8 offsets, .41-.57 against .36-.42): traced. t14 wake of body 16 re-decides INTERCEPTING into ATTACK on 20 (t15, 20 loses 12 hp: the 16<->20 pair that was locked); combat_initiated 15 -> 19, combat_resolved 10 -> 13, kills 6 -> 8; alive at end 31 -> 30 of 38.
Known follow-ups: the stale_ticks counter (7 on body 15) is the finding-1 ticket; approach memory flag is present on re-decided bodies but no KITING move was involved at a first divergence (finding-3 ticket not implicated at a first divergence). Contracts: the cooperation/contract counts of these runs are the already-filed contract ticket.
