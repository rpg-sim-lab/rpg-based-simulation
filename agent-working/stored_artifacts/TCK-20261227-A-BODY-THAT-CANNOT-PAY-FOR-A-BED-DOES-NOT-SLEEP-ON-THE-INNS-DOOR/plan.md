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

## The rule
With no bed it can use, a tired or hurt body rests on an allowed tile. The sleep goal, the recover goal and the REST act read one function.

A tile is allowed for a body when all hold:
1. a REST there would not be refused (the test inside `no_bed_in_reach`, asked for a tile and not only for the body's own position);
2. it is at least `door_clearance_tiles` (data, first value 2, Manhattan) from every door tile of every building. A door tile is an orthogonal neighbour of a building tile;
3. it is walkable, no other body the subject perceives stands on it, and its ground does not drain the body's health.

Choice:
- the body's own tile is allowed: it rests where it stands, as today (`rest_here`);
- else the tile it already walks to for this goal is still allowed: it keeps that tile;
- else the nearest allowed tile within `rest_search_tiles` (data, first value 12); ties by row, then column;
- none: the goal is not offered (utility 0). Never a goal that the act will refuse.

No test on coin, kind or building kind beyond the ones the refusal itself makes.

## How it is held
- `rest_here` keeps its meaning: the recorded tile is never a destination (TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS). So the walk gets its own target id, `rest_spot`, beside it in src/core/strategic.py. Its `target_position` is the destination. No new field and no new record.
- The project stays the same one. `rest_spot` becomes `rest_here` when the body stands on any allowed tile, `rest_spot` or `rest_here` becomes a bed when a bed opens, and `rest_spot` moves when its tile is no longer allowed. These use the existing re-point and the `_MOVING_TARGET_IDS` table in src/ai/goals/live_record_route.py.
- Arrival is "stands on an allowed tile", not "near the target": the usual arrival also accepts a neighbour tile, which may be too close to a door.

## Steps
1. Data and schema: the two values under `sleep` in data/content/strategy/activity_settings.yaml, with schema and accessor.
2. One module src/engine/rest_tile.py: `rest_refused_at(state, entity, tile)`, `may_rest_at(...)`, `rest_tile_for(...)`. `no_bed_in_reach` calls the first one, so the act and the goal cannot differ. The own tile is judged with the true building beside it; other tiles use the buildings the body remembers. A forgotten building is found on arrival, and the body picks again.
3. SleepScorer and RecoverScorer ask `rest_tile_for`. The recover goal keeps its present-threat check.
4. Routing: re-points above. `walk_left_over` and `_rest_here_at_candidate` stay for `rest_here` only.
5. src/engine/tactical_rest.py: `rest_in_place_update` starts a rest only on an allowed tile; a body on its way to a `rest_spot` keeps walking. A collapse is not a choice and is unchanged.
6. Texts: Bible chapter 04 (the refused-rest paragraph and the rest-here one), divergence 2.319, the mechanism row that owns sleep, the comment at `REST_HERE_TARGET_ID`.

## Tests
Unit: each of the three conditions alone; own tile first; tie order; bound; keep the chosen tile; none means utility 0; the act and the goal agree for every tile round an inn (one parametrised test over the area).
Real kernel, default flags, humans and one other kind that keeps coin, red before the change:
1. a broke, tired body on the inn's door sleeps on another tile, is not refused twice and does not collapse;
2. six broke, tired bodies round one inn: all sleep, no door tile is slept on, and a body with coin gets a bed;
3. the chosen tile is taken on the way: the body picks another one and sleeps;
4. a hurt body with no usable bed (recover) does the same.
Controls: a body with coin and a free bed lodges; a tired body far from any building sleeps where it stands and does not walk; a wild animal beside an inn is not refused by the bed rule, and moves only for the door clearance.
Existing files that must stay green: every test that names `REST_HERE_TARGET_ID` or `no_bed_in_reach`, tests/mechanic_scenarios with @slow, tests/unit/{ai,engine,strategic,content,tools}, tests/architecture.

## Risks
- Bodies near any building now walk a few tiles before sleeping. Expected and wanted.
- Occupied tiles go through the perceived-body reader, or the architecture test on true-map reads fails. No allow-list row is added.
- The search looks at up to 313 tiles, only when the own tile is not allowed.

## Room round the inns (counted from the terrain and buildings of batch 52007441323)
Within 12 tiles of the first inn of each of the 12 worlds, 287 of 311 walkable tiles are at least 2 tiles from every door (303 at least 1). A second inn has 300 of 312. Draining ground was not taken off. So the clearance does not need to give way; "none" stays as the safe answer for a place no batch world has.

## Watch after the merge
Watch: in hero_guild_routing and resource_dense_basin, the share of time all four inn doors are held (77, 77, 74 and 66% in batch 52007441323; 1, 6, 32 and 9% in 51892200015), collapses per run, and sleep goals that end within 12 ticks on a door tile per 10,000 body-ticks (33.4, 31.2, 21.3 and 17.6; before 1.7, 13.8, 11.9 and 5.8). Wrong if: collapses stay above the older batch's level, or bodies with enough coin still wait outside while beds are free.

## Worker runs
Step A: steps 1 to 3 with unit tests. Step B: steps 4 to 6 with scenarios. No push, no merge.

## Not here
Who else holds doors (read again after the merge; the designer rules on that table). Report numbers: a ticket for the daily report.
