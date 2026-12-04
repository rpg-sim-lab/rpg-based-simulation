---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK
artifact_type: plan
tags: []
---

# Plan: keep the merged update when an action is rejected

*Written at close (hand-orchestrated, owner-directed, #715 7254824036 option A1): reconstructs what was done, not a pre-implementation plan.*

1. In `ActionRoutingPhase.route` change the three writes that rebuild an actor's update from its ORIGINAL update (`replace(ent_upd, task=...)`) to `replace(refined_entity_updates.get(eid, ent_upd), task=...)`: failed legality, failed readiness, and the no-self-update annotation.
2. Leave the `:238` pre-phase-snapshot guard and turn order alone (designer question, open).
3. Tests first, then docs: divergence 2.230 (Bug Fix), ch02 paragraph, ledger COMB-361.
