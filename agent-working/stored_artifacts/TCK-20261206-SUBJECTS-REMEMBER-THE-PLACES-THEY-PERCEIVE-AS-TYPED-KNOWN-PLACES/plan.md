---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES
artifact_type: plan
tags: []
---

# Plan: subjects remember the places they perceive as typed known places (S1, the writer only)

**Written at close (2026-12-07).** The plan was carried in the ticket and in rpg-planner's dispatch (#1045 7460282303 and replies) during the work; this file restates what was built so the artifact set is complete. Nothing here was run for this file.

## Steps as built
1. Typed memory: `KnownPlace` and `PlaceSign` in `src/core/cognition.py`; `SpatialMemory.known_places`, in `to_canonical_dict()` only when non-empty (no proof-digest bump); checkpoint row in `FIELD_RULES` (empty mapping).
2. Writer: `src/engine/known_places.py::KnownPlacesPhase`, always on, after memory_update, staging `EntityUpdate(cognition_bundle_set)`. Arrival every tick; perceived places on `(tick + id) % place_perception_every_ticks == 0`. Bounded to K per place_kind, ties by place_id. Writes on substance, refresh of `last_seen_tick` only at `known_place_refresh_ticks` age.
3. Starting knowledge (`starting_places`): settled keepers of coin know their settlement-type region's buildings at t0 and at a birth; homed creatures know usable food within `home_food_radius_tiles` of home. Newborn home: the mother's home, else the birth tile (`newborn_home`).
4. Data: `perception_settings` gains place_perception_every_ticks, known_places_per_kind, place_signals, settlement_region_types, home_food_radius_tiles, known_place_refresh_ticks (the last two required).
5. Docs and parity: KNOW-05, Bible chapter 04, strategic_cognition ledger (STRAT-363 stays `missing` until the readers move), perf inventories, the mechanisms.yaml `known_places` entry and its generated views.

## Out of scope
Readers (S2a, S2b, S3), dispersal of young, any optimisation (owner 11-30).
