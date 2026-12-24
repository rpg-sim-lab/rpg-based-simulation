---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END
phase: inprogress
date: 2026-12-24
tags: []
---

# Test plan

- Run ledger: two leaks that cancel out, an added body's purse, a leak on its own tick, the limit of five.
- V6: leaking ticks fail it; an old tally keeps the old check.
- Real kernel: a phase outside the resolver adds coin on tick 3 and removes it on tick 5. Control: no leak.
- Real pipeline: a priced question and a meal on one tick, with coin for both and for one.
