---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-RUNNING-COSTS-BREATH
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read at db671f63b2, nothing run. Step times are those before the walking clock.

- Stamina component: current 100, largest 100, back 2 a tick, 8 at rest, line 10, penalty 0.7. **Not in the state digest**: six GAP rows.
- A step or a swap costs 3 in any mode. A plain blow costs a hard-coded 5 (the constant says 8), an area blow 10, a skill its own cost; free swings and harvest cost nothing. Blows and steps are never refused for stamina, skills are.
- Below 10 stamina plain, skill and free blows are 30% weaker, area blows not.
- Largest stamina: a formula 50 + 5 x endurance has no caller. Every level gives endurance 2 already; today it adds only health.
- Movement modes do not change a step's time. Their factors feed only the readiness gate. No code chooses a speed today, so running is new and not a second copy.
- The chase: the engage scorer and the comparison start it, the pursuit branch carries it out, the comparison every 10 ticks ends it. The leash rule's count of chase ticks has no writer.
- The flight: FLEE when something is engaged or closing, else KEEP_AWAY; `flight_from` picks the tile; a held flight ends when no pursuer closed recently or is stronger, near and coming.
- Body states: data rows, one so far (`injured`); generic hold, event and pace. Only the measure's name list and one measure entry are tied to health. The quick test "did an input move" will be true nearly every tick for stamina: keep it to a compare of two numbers.
- Text to change: Bible 01 (stamina formula, costs, regeneration), 02 (tired blows), 03 (load and stamina), 04 (tired reading), damage contract; the combat overhaul spec's line on 15% was never built. Ledger COMB-074/075 at the milestone. Divergences 2.38, 2.259, 2.320.
- Tests that state today's rules: test_rpg_depth, test_movement_wait_and_anti_oscillation, both test_body_states, test_recover_lines, test_resting_awake, the stamina refill test.

Not confirmed: whether a daily world ever reaches 10 stamina today.
