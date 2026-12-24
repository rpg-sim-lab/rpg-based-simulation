---
status: historical
layer: frontend
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
phase: done
date: 2026-12-24
tags: []
---

# Plan: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD

1. ReadModelCache.compute_tick_delta: a dirty body dead in place goes to `removed` once; a reported-dead id set (read-model state only) stops a later change (loot, decay) or a full scan from sending it again; a body that lives again is `changed` and leaves the set. Ids iterate sorted. The set is cleared in clear().
2. V2EngineManager._build clears the read cache, so reset() starts clean (reused ids are not hidden).
3. present_entity_summary gains combat.range and identity.faction_name (same rule as the slim record, shared helper _faction_name).
4. Frontend: frontend/src/hooks/liveMapEntities.ts (pure: page loader of living bodies, summary→slim, ordered delta apply). useSimulation: on open, after handshake, load every living body through the paged route; buffer deltas during the load and apply them after; the loaded set replaces the map; a failed page closes the socket and the reconnect loads again; a stale connection's load or delta is dropped; READY on the first applied delta as before.
5. Tests: API tests in tests/unit/api/test_read_model_cache.py (pin changed with the reason in its docstring); hook tests in frontend/src/test/useSimulation.test.tsx.
6. Docs: docs/engine/contracts/frontend.md, api_protocol_contract.md; parity INFRA-388.

Limits: read models and frontend only; no simulation, cognition or event change.
