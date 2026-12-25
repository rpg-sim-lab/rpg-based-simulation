---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK
phase: inprogress
date: 2026-12-25
tags: [combat, legality, engine]
---

# Plan

1. `legality.py`: move the mover's own two checks (frozen or stunned; readiness below the step's cost) into one function that `verify_movement_legality` calls, keeping its refusal order (status, occupancy, readiness). No behaviour change by itself.
2. `movement.py`, reroute rung: the tile goes through `verify_movement_legality` (the ruled shape).
3. `movement.py`, yield rung: runs only when the mover passes the function from step 1. **Needs a ruling** (the ticket ruled the reroute only).
4. `movement.py`, step 5: the free swing and its hold run only when the step succeeds, so a refused replan takes no swing. **Needs a ruling**: it also changes today's occupancy replans. The other choice is a ticket of its own, landed first.
5. Combat laws chapter: a blocked body reroutes only onto a tile it could legally step to.

## Third ruling asked (planner, 2026-12-25)
(c) A refusal for exhaustion or status leaves `wait_count` unchanged, so no target drop and no congestion blocker follow. It must be decided by the mover check from step 1, not by the reason code: an exhausted body facing an occupied tile reads as an occupancy refusal. If yes, "what the body does instead" below becomes: it waits, count unchanged, and the target is kept.

## What the body does instead
It waits. `wait_count` grows by 1 per refused call, uncapped; from 5 it drops its target and path each time and is weighed by cognition again. Exhaustion ends by regeneration (at most 10 ticks at the default rate, HOLD), and the next step resets the count. Frozen or stunned lasts as long as the effect. The count is left counting these as congestion (out of scope in the ticket).

## Pins and hashes
Not known without a run. Any world where a body rerouted or was yielded to while exhausted can move its state hash. A moved pin stops the work and goes to the planner.

## Design-fit
Not triggered: no new record or field, no new seam between domains.
