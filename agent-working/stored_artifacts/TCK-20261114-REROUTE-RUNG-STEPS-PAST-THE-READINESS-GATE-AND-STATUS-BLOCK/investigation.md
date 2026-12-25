---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK
phase: done
date: 2026-12-25
tags: [combat, legality, engine]
---

# Investigation (code reading on main bb49374d1; nothing run)

- Reroute rung (3.3, `movement.py`): from `wait_count >= 2` it checks the neighbour with `verify_occupancy` only. Confirmed as the ticket says.
- **Yield rung (3.2) has the same hole, which the ticket denies.** `_yield_update` returns the occupant's displacement and the caller then sets `success = True` with the mover's step unchanged: the mover enters the tile. It never checks the mover's status or readiness. It is reached by an exhausted body because legality reports occupancy before readiness, and by a frozen or stunned one because the sidestep refusing does not stop the ladder.
- So a gate on the first refusal's reason code would not work: an exhausted body facing an occupied tile reads as an occupancy refusal.
- Readiness cost is `move_cost / max(0.1, speed)`: HOLD needs 100, WANDER 20, PURSUE about 8.3; regeneration is 10 per tick. An attack sets readiness to 0, so the exhausted body is often an engaged one.
- After the fix a refused body adds 1 to `wait_count` per call, with no cap. From 5 on, every refused call also clears its target and path (replan), and `wait_count >= 5` marks it for tier-1 cognition and a congestion blocker. A successful step resets it.
- **The replan path runs the free-swing block** although the body does not move: a refused, engaged body at `wait_count >= 5` can take an opportunity attack. Today the reroute keeps an exhausted body from getting there; the fix removes that.
- No code in `src/` creates a frozen or stunned effect, so those two are unreachable in play today. `actor_validity` strips their navigation proposals, but a stored target is still walked.
- Docs: the combat laws chapter says a blocked body reroutes from its second wait on, with no legality condition. The ledger is updated per milestone; the PR body names the movement readiness gating entry.
