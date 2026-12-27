---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR
artifact_type: plan
date: 2026-12-27
tags: []
---

# Plan: a body rests only on a tile where its rest will not be refused

Base: main 1e02979e1. Divergence 2.319. Rule: rpg-designer 2026-12-27, shape (a).

## The rule (v2, after the design-fit review; confirmed by rpg-designer 2026-12-27)
With no bed it can use, a tired or hurt body rests on an allowed tile. The sleep goal, the recover goals and the REST act read one refusal test.

Never allowed: a tile where a REST would be refused, and a door tile (an orthogonal neighbour of a building tile).
A tile to walk to must also be: walkable; free of any body the subject perceives (`uncapped_perceived`, because the default reader keeps 5 bodies); inside the subject's home range (`way_in_range`; for a body that already stands outside its range, the range does not limit the choice); not given up by its own walk record (`destination_open`); and not in a region with a higher hazard level than the one it stands in. The level is read, never the floored drain per tick, which is 0 on many ticks.
Clearance: at least `door_clearance_tiles` (data, 2) from every door tile; 1 only when no tile within the search has 2.

Choice:
- asleep or lodged: the body keeps its place, whatever its tile is;
- its own tile is not refused, is no door tile and has the clearance: it rests where it stands, as today (`rest_here`). Draining ground alone never stops that;
- else the tile it already walks to for this goal, while that is still allowed;
- else the nearest allowed tile within `rest_search_tiles` (data, 12); ties by row, then column;
- none at all: the goal is not offered. Never a goal that the act will refuse.

No test on coin, kind or building kind beyond the ones the refusal itself makes. The refusal and the clearance of the own tile use the true buildings beside it; other tiles use remembered buildings, and a building met on arrival makes the body pick again. `static_obstruction` reads the true map; that is accepted, as for every walk.

## How it is held
- `rest_here` keeps its meaning: the recorded tile is never a destination (TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS). So the walk gets its own target id, `rest_spot`, beside it in src/core/strategic.py. Its `target_position` is the destination. No new field and no new record.
- The project stays the same one. `rest_spot` becomes `rest_here` when the body stands on any allowed tile, `rest_spot` or `rest_here` becomes a bed when a bed opens, and `rest_spot` moves when its tile is no longer allowed. These use the existing re-point and the `_MOVING_TARGET_IDS` table in src/ai/goals/live_record_route.py.
- Arrival is "stands on an allowed tile", not "near the target". The usual arrival accepts a neighbour tile, so `_reach_location_step` must keep the target until the last step is made. Stated and tested.

## Steps
1. Data and schema: the two values under `sleep` in data/content/strategy/activity_settings.yaml, with schema and accessor.
2. The refusal test stays where it is (`building_services.no_bed_in_reach`) and takes a tile. A new module src/engine/rest_tile.py imports it and holds `may_rest_at(state, entity, tile, clearance)` and `rest_tile_for(state, entity)`. `building_services` never imports `rest_tile` (`known_places` imports `building_services`; the other way round is a cycle). `rest_tile` reads places through `known_places_of`, and the hazard level from the region record, not from src/world/environment.py (a layer break).
3. One nearest-tile search: extract it from `lodging.leave_tile` with a predicate and let `leave_tile` use it. If `tactical_destinations._nearest_open_tile` fits without a change of result, it uses it too; else say why in the ticket. No third search.
4. SleepScorer, RecoverScorer and `adventure_scorer._resolve_placeholder_target_pos` ask `rest_tile_for`. `sleep_pull` gets the travel to the spot, not 0. RecoverScorer keeps its present-threat check.
5. Routing in live_record_route.py: `rest_spot` to `rest_here`, either to a bed, and `rest_spot` to another tile, on the same project. A resumed or orphaned record takes the candidate's tile (`_resumed_at_candidate`, `_rest_here_at_candidate`).
6. `fused_strategic_pass`: a material blocker starts no walk for `rest_spot`, as for `rest_here`. A sleeping body never gets a walk target from this rule.
7. src/engine/tactical_rest.py: `rest_in_place_update` starts a rest only on an allowed tile; a body on its way to a `rest_spot` keeps walking. A collapse is not a choice and is unchanged.
8. Texts: Bible chapter 04 (the refused-rest paragraph and the rest-here one), divergence 2.319, the mechanism row that owns sleep, the comment at `REST_HERE_TARGET_ID`.

## Tests
Unit: each condition alone; own tile first; tie order; bound; keep the chosen tile; none means utility 0; the act and the goal agree for every tile round an inn (one parametrised test over the area).
Real kernel, default flags, humans and one other kind that keeps coin, red before the change:
1. a broke, tired body on the inn's door sleeps on another tile, is not refused twice and does not collapse;
2. six broke, tired bodies round one inn: all sleep, no door tile is slept on, and a body with coin gets a bed;
3. the chosen tile is taken on the way: the body picks another one and sleeps;
4. a hurt body with no usable bed (recover) ends on an allowed tile and stays there (a recover project idles, it does not REST);
5. a body asleep on a door after a collapse is not walked away while it sleeps, and does not lie down there again after it wakes.
Loops, as unit or kernel tests: a leashed animal does not pick a tile outside its range, and one that already stands outside it still gets a tile (unit row, asked by rpg-designer); a given-up tile is not picked again; two occupied tiles that are seen only from close by do not alternate for ever; a body in a draining region still sleeps.
Controls: a body with coin and a free bed lodges; a tired body far from any building sleeps where it stands and does not walk; a wild animal beside an inn is not refused by the bed rule, and moves only for the door clearance.
Existing files that must stay green: every test that names `REST_HERE_TARGET_ID` or `no_bed_in_reach`, tests/mechanic_scenarios with @slow, tests/unit/{ai,engine,strategic,content,tools}, tests/architecture.

## Risks
- Bodies near any building now walk a few tiles before sleeping. Expected and wanted.
- Occupied tiles go through the perceived-body reader, or the architecture test on true-map reads fails. No allow-list row is added.
- The search looks at up to 313 tiles, only when the own tile is not allowed.

## Room round the inns (counted from the terrain and buildings of batch 52007441323)
Within 12 tiles of the first inn of each of the 12 worlds, 287 of 311 walkable tiles are at least 2 tiles from every door (303 at least 1). A second inn has 300 of 312. Draining ground was not taken off. The step to a clearance of 1 is a safety net for places no batch world has.

## Watch after the merge
Watch: in hero_guild_routing and resource_dense_basin, the share of time all four inn doors are held (77, 77, 74 and 66% in batch 52007441323; 1, 6, 32 and 9% in 51892200015), collapses per run, and sleep goals that end within 12 ticks on a door tile per 10,000 body-ticks (33.4, 31.2, 21.3 and 17.6; before 1.7, 13.8, 11.9 and 5.8). Wrong if: collapses stay above the older batch's level, or bodies with enough coin still wait outside while beds are free.

## Built in step A (details the plan did not fix)
- `rest_tile_for(state, entity, kind, walk_id="rest_spot")`: `kind` gives the walk-record purpose and picks the project whose walked tile is kept; `walk_id` is the objective target of that walk (the adventure recover route passes its own `adventure:recover`).
- `may_rest_at(..., clearance=1)` is the act's test (not refused, not a door tile). The goal asks it with the data clearance for the own tile first.
- `_nearest_open_tile` is not reused: it orders by square ring then (x, y), so sharing it would change flight results. The shared search is `lodging.nearest_tile`.

## Worker runs
Step A: steps 1 to 4 with unit tests. Step B: steps 5 to 8 with scenarios. No push, no merge.

## Not here
Who else holds doors (read again after the merge; the designer rules on that table). Report numbers: a ticket for the daily report.
