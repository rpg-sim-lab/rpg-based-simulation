---
status: historical
layer: frontend
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
phase: done
date: 2026-12-24
tags: []
---

# Test plan: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD

API (pytest tests/unit/api/test_read_model_cache.py, plus tests/api/test_ws_protocol.py and the read-model tests):
- dead in place reported removed exactly once; not again on a later change or a full scan;
- a body that lives again is changed, and removed again if it dies;
- clear() forgets reported ids (reset reuses ids);
- summary carries what the map draws (range, faction name, position, level equal to the slim record).
Frontend (vitest, frontend/src/test/useSimulation.test.tsx):
- every living body after connect before any delta, across pages;
- a body dead before connect is not drawn;
- a removed body is dropped;
- a delta during the first load: a body removed meanwhile does not come back, a move and a birth are kept;
- a reconnect replaces what the map held;
- a page failing halfway leaves no partial map and the reconnect loads again.
Live: one run on a server with the fix (world dungeon_crawl, seed 42): dead bodies leave, every living body drawn from the first load.
