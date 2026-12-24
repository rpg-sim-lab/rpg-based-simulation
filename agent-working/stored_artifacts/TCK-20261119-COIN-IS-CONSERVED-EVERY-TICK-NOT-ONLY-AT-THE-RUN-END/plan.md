---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END
phase: inprogress
date: 2026-12-24
tags: []
---

# Plan

1. The run ledger compares the world's coin with the last tick's total, minus the purses of bodies this tick added. One total a tick, as before.
2. The tally gets the number of leaking ticks and the first five of them (tick, amount).
3. V6 fails on leaking ticks. An older tally without these fields keeps the check of the run's two ends.
4. Answer whether a coin writer outside the resolver can cut a resolved payment, and pin the answer with a test.

Not in scope: fixing a leak this finds, coin outside the total (chests, home storage, currency items), gate-world runs.
