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

## Rule (tier 7 only; no new stored field)
`build` gets `due_cadence: int = 1`; `fused_strategic_pass` passes `cadence.strategic_intelligence`.
1. A body is **due** when `should_run(tick, id, due_cadence)`.
2. Tier 7 holds non-urgent bodies that are due, or that the sweep interval selects (as today).
3. Due bodies come first. Let D = all eligible bodies due this tick (urgent ones included), sorted by id, N = len(D), k = tick // due_cadence. A due body of rank i is ordered by `(i - k) % N`.
4. Then the not-due sweep bodies, in today's rotation. They get the slots left over.
5. Budget, slot count, urgent tiers and their order: unchanged.

## Bound
A due body is served within **N - s + 1 of its own due passes**, N = eligible bodies sharing its due tick, s = sweep slots (at least 1; `max(budget - urgent, 1)`).
Why: k rises by one on each of its due passes, so its position `(i - k) % N` falls to 0 within N passes, and urgent members of D only leave fewer bodies ahead of it.
Ranking over all of D, not over the sweep list, is what keeps the bound when bodies move in and out of the urgent tiers.
Holds while D, the cadence and s do not fall: a birth, death or stun shifts ranks once; a mode change (new cadence) restarts the count.

In ticks, for bodies sharing a due tick, the wait is at most (N - s + 1) x cadence: with one slot, 10N at cadence 10, 20N constrained, 50N degraded, 100N survival (N is about living bodies / cadence).

## What changes besides the order
- Accepted by rpg-planner: each not-due body that loses a slot becomes due itself within one cadence.
- Under a sweep interval that does not divide the cadence, due bodies now enter tier 7 on every due pass (step 2). Candidates stay within the same slot count.
- A not-due sweep body gets a slot only when due ones leave one. It has no goal or concern pass that tick, but it loses some of the pass's other work (route retarget, regroup to town,
  lead checks). Blocked bodies and pending give-ups are urgent tiers and are unaffected.
- More slots go to bodies that use them, so goal passes per tick rise. Reported, base against head.
- With `due_cadence` 1 every body is due, so the rotation runs over ranks among all eligible bodies instead of the sweep list.

## Steps
1. Unit test (red on main), then the queue change and the one caller.
2. Bible ch04 (the rule and the bound), a new STRAT parity entry (no STRAT-PERF-001 entry exists in the ledger; the number is fixed at merge time), a divergence row (number at merge time). The divergence and
   `docs/engine/performance_contract.md` section 7 say the sweep interval now thins only bodies that are not due and the slot cap still holds.
3. Proof in the order of test_plan.md.

## Not done
No change to urgent tiers, budgets, cadences or the red integration case. Why about 20 bodies are urgent is not looked at here.
