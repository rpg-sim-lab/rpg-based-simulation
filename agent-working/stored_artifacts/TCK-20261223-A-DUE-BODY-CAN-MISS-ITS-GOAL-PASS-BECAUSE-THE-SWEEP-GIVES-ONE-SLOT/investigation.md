---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT
phase: inprogress
date: 2026-12-23
tags: [strategy]
---

# Investigation

Labels: inspected = source read; measured = rows of q302 (`town-defence/diag/out_run2/{base,head}/hunger.jsonl`), read again here.

## Queue (inspected, `src/systems/strategic_systems/work_queue.py`, main b14ebe93e)
- Urgent tiers 1-6b are served in full. Tier 7 takes a body only when `(tick + id) % sweep_interval == 0`, rotates the list by `tick % len(list)`, and fills up to `max(budget, urgent)`;
  the length is checked after an append, so the sweep gives `max(budget - urgent, 1)` slots.
- The only pipeline caller is `fused_strategic_pass`. There a body's goal pass is due when `should_run(tick, id, cadence.strategic_intelligence)`; the queue is not told the cadence.
  The other two callers of `build` have no caller in `src/`.
- Every runtime mode sets `concern_evaluation` equal to `strategic_intelligence`.
- The governor's sweep interval is 1, 3, 5, ... by mode, and cadence is 10, 20, 50, 100. Where the interval does not divide the cadence (3 with 20), a due body is in the sweep only on some of
  its due ticks, so a rule that only reorders the sweep cannot bound the wait.

## Diagnosis rows (measured)
- The strategic pass runs on the **profile** cadence (`kernel.py` passes `self._profile.cadence`; PROD_SMALL: goals 20, concerns default 10). The probe logged `policy.system_cadence` (10),
  which the pass does not use, so its "due" column is wrong. The ticket's ticks are right: body 13 is due on 7, 27, 47, 67, 87, 107; in the queue 3 of 6 on base, 0 of 6 on head.
- Budget 10, sweep interval 5 (the probe's "sweep" key holds the interval). Urgent bodies about 20; where body 13 was served it was last (the single sweep slot).
- The step 5 probe logs the `cadence` argument the pass receives.
