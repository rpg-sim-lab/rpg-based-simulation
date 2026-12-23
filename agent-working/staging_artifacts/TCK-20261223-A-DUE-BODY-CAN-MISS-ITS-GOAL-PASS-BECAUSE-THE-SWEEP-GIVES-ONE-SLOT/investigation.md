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
- Run settings on every row: cadence 10, budget 10, sweep interval 5 (the probe's "sweep" key holds the interval).
- Body 13 is due on 7, 17, 27, ... 117 (every 10 ticks), not every 20 as the ticket says. In the queue on those 12 ticks: base 7, head 4. On the ticket's six ticks (7, 27, ... 107): base 3, head 0.
- Where it was served it was last in the queue (the single sweep slot); urgent bodies numbered about 18 to 24.
