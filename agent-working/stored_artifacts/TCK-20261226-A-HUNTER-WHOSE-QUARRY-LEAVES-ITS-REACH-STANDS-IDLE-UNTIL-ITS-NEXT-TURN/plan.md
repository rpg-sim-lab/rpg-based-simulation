---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN
artifact_type: plan
date: 2026-12-26
tags: [combat]
---

# Plan (written at close, after implementation, because route R2 asks for it; not reviewed before the code)

1. Add `just_left_swing_reach` to `src/engine/tactical_hold.py`: the held subject stepped on the previous tick from a tile in the body's attack reach.
2. `_has_idle_strike` in `src/engine/scheduler.py` asks it. No second wake and no new stored field.
3. Unit rows, a kernel scenario with a control on the old rule, and the three docs the ticket lists.
4. Not done: kill-rate tuning, the parity ledger (milestone update).
