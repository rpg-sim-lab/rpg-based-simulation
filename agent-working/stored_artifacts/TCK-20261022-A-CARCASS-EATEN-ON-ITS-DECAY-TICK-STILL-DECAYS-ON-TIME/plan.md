---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261022-A-CARCASS-EATEN-ON-ITS-DECAY-TICK-STILL-DECAYS-ON-TIME
phase: open
date: 2026-12-25
tags: []
---

# Plan

1. `apply_plan.py`: a body at its `decay_tick` is not put back by `corpses_add_or_update`.
2. `corpse_goods.leave_decayed_goods`: for each decaying body, what leaves is the updated body when a meal or a part loot left one, the tick-start body when nothing touched it, nothing when a loot took it whole. So its coin and goods go to the ground on this tick.
3. `economy.py`: the same filter drops the record of a whole take and, for a part take on the decay tick, writes the remainder (none when 0).
4. `run_ledger._count_meat`: for a body that left with an updated version in the tick's update, `taken` gets the difference and `vanished` the rest.
5. Bible ch03 3.2: "a take on the decay tick resolves before the decay; the remainder decays" (the ticket's sentence).

No new state, seam or field, so no design-fit. State hashes move where a body is eaten or part-looted on its decay tick. No pin is expected to move; the three tests of the re-added file change their expectation (body gone that tick, record = remainder), and that change is named in the PR body.

Kill loot later adds its `RESOURCE_DECAYED` records from the same two places.
