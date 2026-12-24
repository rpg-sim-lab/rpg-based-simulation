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

# Plan

## Rule, draft 2 (design-fit verdict applied; tier 7 only; no new stored field)
`build` gets `due_cadence: int = 1`; `fused_strategic_pass` passes its goal cadence (`profile.cadence.strategic_intelligence`).
1. `step = cadence * ceil(sweep_interval / cadence)`. A body is **due** when `should_run(tick, id, step)`.
2. Tier 7 holds non-urgent bodies that are due, or that the sweep interval selects. Step 1 keeps the interval as the governor's relief: a due body never runs more often than it.
3. Due bodies come first. D = living, active bodies due this tick, stunned and frozen ones **included**, sorted by id; N = len(D); k = tick // step; rank i is ordered by `(i - k) % N`.
4. Then the not-due sweep bodies, in today's rotation, for the slots left over. Budget, slot count and urgent tiers: unchanged.

## Bound
Within **max(1, N - s + 1) of its own due passes**, s = the smallest slot count over the window; in ticks at most that times `step` (one slot: N x 20 in PROD_SMALL).
A birth or death in D, or a change of step, restarts the count. A stun or freeze does not.

## Not-due bodies (accepted as a delay, disclosed)
Concerns run at cadence 10 by default and goals at 20 (PROD_SMALL), so a body not due for goals can have concerns due. When it loses a slot it also loses craft/collect completion,
closed-target clearing, the capacity cap and return-to-town until its next due pass. The probe counts concern passes and goal passes, base against head, and not-due lost slots.

## Steps
1. Unit test (red on main), then the queue change and the one caller.
2. Bible ch04 (the rule and the bound), a new STRAT parity entry (no STRAT-PERF-001 entry exists in the ledger; the number is fixed at merge time), a divergence row (number at merge time); `docs/engine/performance_contract.md` section 7.
3. Proof in the order of test_plan.md.

## Not done
No change to urgent tiers, budgets, cadences or the red integration case. Why about 20 bodies are urgent is not looked at here.
