---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261022-A-CARCASS-EATEN-ON-ITS-DECAY-TICK-STILL-DECAYS-ON-TIME
phase: open
date: 2026-12-25
tags: []
---

# Investigation (main 105ab6070)

Still happens. `tests/unit/engine/test_no_meat_decay_record_for_a_readded_carcass.py` asserts that the partly eaten body survives its decay tick and leaves a tick later, and its 3 tests pass on main.

- `apply_plan.py` (Corpses & Decay): pops bodies at `decay_tick` and those in `corpses_remove`, then re-inserts everything in `corpses_add_or_update`.
- `corpse_goods.leave_decayed_goods`: skips any body a transfer touched or put back, so its goods are not left that tick either.
- `economy._without_decay_of_looted_bodies`: the record-only fix (`NO-MEAT-DECAYED-RECORD...`) has landed; it drops the record of a re-added body. Under the designer's ruling that half is removed (the ticket's last assumption).
- `run_ledger._count_meat`: a body gone this tick books all its tick-start meat as `looted` or `vanished`. With a part take on the last tick that would book the eaten unit as vanished and disagree with the record.
- Zero-meat convention: no record when no meat is left (`_meat_decayed_events`).
- `risen.py` already skips a body on its decay tick.
