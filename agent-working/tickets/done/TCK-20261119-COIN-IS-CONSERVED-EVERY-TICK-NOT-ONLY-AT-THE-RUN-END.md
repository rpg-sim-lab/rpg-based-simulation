---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END
phase: done
date: 2026-11-19
tags: []
---

# TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END

## Title
A per-tick coin-conservation Hard Law check: total_coin(after) - total_coin(before) - declared == 0 every tick, so any phase's coin leak is caught when it happens (V6 moved from the run's end to every tick)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 9; src small; layers 1

## Request Summary
rpg-designer's ruling (2026-11-19), while reviewing the P0 coin fix TCK-20261118-A-SERVICE-PAYMENT-WITH-NO-PAYEE-DESTROYS-COIN:
- The "applied debit == resolved debit" invariant is NOT in the P0.
- Lane C's inspection settles the resolver's own sequence: resolve_all's running purse includes earlier same-tick resolver debits.
- But gold writers exist outside the resolver (e.g. action_intent.py:217), and no check catches a leak from another phase.

So: a HardLawMonitor invariant every tick, total_coin(after) - total_coin(before) - declared_coin == 0, using the same holder set as V6 (treasury.total_coin). It subsumes "applied == resolved".

## Scope
1. A new HardLawMonitor invariant over treasury.total_coin per tick, with declared world-creation coin as the only allowed delta, as in V6.
2. The question carried with it: can any gold writer outside the resolver cut a resolved debit (the apply clamp, inventory.py:230)? Inspect, then test.
3. Tests: a synthetic leak in a non-resolver phase trips the invariant on that tick; a balanced tick passes.

## Out of Scope
- The oracle-gap class (chests, home storage and currency items, which are outside total_coin). That's a separate oracle change, if ever.
- Fixing leaks the invariant finds: each becomes its own ticket.

## Acceptance Criteria
- The invariant trips on the exact tick of a synthetic leak and names the tick and the coin delta.
- On the 3 gate worlds at s42 and cf s46 at the P0's fix head, it reports 0 violations (a run under an S9). Any violation is a finding and goes to rpg-designer.
- The perf NFR: the per-tick cost is measured and stated (one total_coin per tick).

## Related Tickets
- TCK-20261118-A-SERVICE-PAYMENT-WITH-NO-PAYEE-DESTROYS-COIN (the P0)
- TCK-20261119-RECRUIT-CHEST-AND-CRAFTING-COSTS-DEBIT-THE-PAYER-WITH-NO-PAYEE (the sibling P1)
- TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS (filed here)

## Related Docs
- docs/mechanics/03_economic_laws.md (conservation), docs/observability/ (hard laws)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/coinbreach/ (the V6 trace and the sink run)

## Related Code Areas
- src/observability/ (HardLawMonitor), src/core/treasury.py (total_coin), src/core/models/inventory.py:230 (the apply clamp), src/engine/action_intent.py:217

## Durable state, lifecycle and clocks
No durable state. The invariant reads state at tick end, and observability only reports.

## Assumptions / Open Questions
- Lands after the P0, so the invariant starts green on the gate worlds.

## Problem
The run's coin check (V6) compared only the run's first and last totals. Two leaks that cancel out passed, and a leak that was seen had no tick.

## Approach
- The run ledger compares the world's coin with the tick before, on every tick, minus the purses of bodies that tick added.
- It keeps the number of leaking ticks, and the tick and amount of the first five. V6 fails on them.
- Tallies written before this change are still judged by the run's two ends.

## Revert Path
Revert the commit. Nothing durable is written, and no other code reads the new tally fields.

## Implementation Notes
- Built in the run ledger, not in the hard-law monitor (planner's decision). The ledger already added up the coin once a tick, so the cost does not change: 7 to 8 microseconds a tick, measured on two worlds with 30 and 55 bodies.
- Scope 2, can a coin writer outside the resolver cut a resolved payment? No. The resolver reads the purse after such a debit and refuses what is left over. A test pins it with a purse that pays both and a purse that pays one.
- A payment can still be cut by a second resolver pass (found by the independent review). A body that pays and dies on one tick leaves its heir the coin it held when the tick began, so the world gains the price. The per-tick check names that tick. Filed as TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS.
- On main, a corpse looted on the tick it decays pays its coin twice. PR #1305 already fixes that: the same scene gives +9 coin on main and 0 on its branch.
- The test also shows a loss that main has today: with `ENABLE_INFORMATION_INTENT_EXECUTION` on (off by default, on in the profile `urban_political_selfmodel_execution_probe`), a priced question takes 5 gold that nobody receives. Added to TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING, not fixed here.
- The gate-world runs in the acceptance criteria were not made (planner's decision, #1093 8024911069: full-world runs happen on main). Two short runs instead: `urban_political` 400 ticks and `frontier_living_world` 200 ticks, seed 42, no leaking tick.
- The new per-tick record also helps TCK-20261201-THE-COIN-TOTAL-DROPS-BY-TWENTY-AND-FORTY-ON-NO-BODY-AND-THE-CAUSE-IS-NOT-LOCATED: the next run that loses coin names its tick.

## Test Summary
- Independent review: no defect in the check; one false conclusion corrected (above).
- Unit, run ledger: two leaks that cancel out are both counted; an added body's purse is not a leak; a leak is named on its own tick; only the first five are kept.
- Unit, metrics: V6 fails on leaking ticks even when the run ends where it began; an old tally keeps the old check.
- Real kernel: coin added on tick 3 and removed on tick 5 by a phase outside the resolver; V6 names both ticks and amounts. Control: no leak, no violation.
- Real pipeline: a priced question and a meal on one tick.
- 930 passed in the resource, observability and architecture folders; the one failure (a constant in the wrong package) is fixed and rerun.

## Files Changed
- src/observability/run_ledger.py, src/observability/rpg_gate_metrics.py
- tests/unit/observability/test_run_ledger.py, tests/unit/observability/test_rpg_gate_metrics.py, tests/unit/resource/test_direct_debit_never_cuts_a_resolved_payment.py, tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py
- docs/mechanics/03_economic_laws.md, docs/engine/known_limitations.md

## Completion Summary
The coin check now runs on every tick. It names the tick and the amount of a leak, and two leaks that cancel out no longer pass.
