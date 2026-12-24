---
status: historical
layer: frontend
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
phase: done
date: 2026-12-24
tags: []
---

# Investigation: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD

## Live check (acceptance 3)
Server `python -m src serve --seed 42`, default world `dungeon_crawl` (V2EngineManager default), watched over the real /api/v1/ws and /api/v1/entities from tick 99 to 2996 (2897 deltas), main 99249d9f9 code.
- First message: `{tick, world_time, entities_count 12, maturity, seed}`, no entity list.
- At tick ~3000, 7 of 12 bodies dead but still in state.entities (ids 3, 7, 8, 9, 10, 11, 12); all 7 had been sent alive in `changed`; `removed` empty in every delta.

## Why the dead stay
No src code writes `StateUpdate.entities_remove` (only apply.py, updates.py merge and dirty.py read it). A death sets `combat.alive=False` (apply.py, patches.py) and the body stays.

## Why test_read_model_cache.py pinned "removed = popped"
TCK-20260821-WS-ENTITY-DELTA-BROADCAST defined removed as "IDs gone from state.entities" (AC 1); its investigation assumed death is an apply.py pop. V1, which it ported, left dead bodies out of its slim snapshot before diffing, so a death came out as removed there. The pin keeps a port premise that is false today. rpg-planner-ubuntu decided the change (2026-12-24).

## Other findings
- V2EngineManager.reset() rebuilds the world but never cleared the read-model cache, so stale DTOs and summaries of the old world could be served for reused ids.
- The paged summary lacked weapon_range and gave the faction as a raw value; the slim record names it.
- Not changed here (simulation, out of scope): nothing pops the dead from state.
