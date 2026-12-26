---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF
artifact_type: plan
tags: [cognition]
---

# Implementation Plan — TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Summary
Version 2 (after design-fit verdict COUPLED on version 1). A shared errand step (walk to a known place, one act, typed end, rest the place a day) with no score, and its first user: a `CURIOSITY` goal with the option "visit". One new typed field, the act. Design-fit review of this plan comes before code (scope 6). Questions Q1-Q5 are open; the steps show the proposed answer.

## Shape
- Project kind = the asking goal's kind; one `REACH_LOCATION` objective; `target` = the place id (`building:12`, never a bare number: that would harvest a node or run a door act), `target_position` = the remembered position, and `errand_act` = the act id (new `Optional[str]` on `ObjectiveState`, like `target_entity_id`: None for every other objective and then left out of the canonical dict, so no other hash moves). An errand is an objective with `errand_act` set; no list of goal kinds.
- Creation path, typed: the scorer's `GoalScore` carries `errand_act` and the generic project branch copies it into the objective. Live-record matching (`project_target_matches`) also compares `errand_act`, so a second act on the same place is a new record.
- Ends, checked in the strategic pass, in this order:
  - gone (`known_place(body, id)` is None): ABANDONED, new `ProjectEnd.PLACE_GONE`.
  - way closed (`propose_target` refuses the position): ABANDONED, `WAY_CLOSED`; an existing `DESTINATION_GIVEN_UP` counts the same.
  - otherwise the act answers, only once the body has arrived: `ARRIVED` (done: COMPLETED, objective RESOLVED), `REFUSED` (ABANDONED, new `ProjectEnd.REFUSED`) or nothing yet.
- The act seam: `ERRAND_ACTS`, act id -> one pure function `(state, body, project, objective) -> Optional[ProjectEnd]`. The step knows no act; a data row naming an unregistered act fails at load. "look" is the only one now: done when `tick - last_moved_tick >= look_ticks`, or `last_moved_tick` None; it never refuses. The arrival and the perception cadence refresh the memory. A later act (sell, ask) adds its own function, and with it whatever performs the act.
- Places come only from `known_places_of`. No read of `state.buildings` or `resource_nodes` in the scorer or step. A lead with no coordinates is not a target (Q2).

## Own land and hunger steps: none moves now
- Own land walks to a computed ring point, not a known place; it rests a point for a period, not a day; its behaviour is pinned by kernel scenes. Moving it needs a "point target" variant: not small.
- Hunger steps (forage, hunt, scavenge, earn, ask, search, seek work) carry need switching, re-pointing and door refusals (SURV-07). Moving them changes starvation behaviour. Later, one at a time.

## Leave it alone for a day
Derived from the body's ended project records: objective `errand_act` == the act, `target` == place id, `ended_by` in {ARRIVED, REFUSED, PLACE_GONE, WAY_CLOSED, DESTINATION_GIVEN_UP}, `tick - ended_tick < rest_ticks` (data, 2400). Precedent `own_land.point_reached_this_period`.
`KnownPlace.refusals` does not fit: its one writer only judges a door the body reached, so way closed needs a second writer; its window is global (600); a good visit is not a refusal. Cost: depends on terminal records being kept (Q3).

## Curiosity bid (scorer, not the step)
- `drive` = `drives.curiosity` of the body's profile (0 bids nothing). Eligible place: not at it, not resting, within `reach_base + reach_per_drive*drive` tiles, and (`tick - last_seen_tick >= stale_ticks`, or `last_seen_tick == 0` and farther than `DEFAULT_RADIUS`) (Q1).
- `dullness` = share of known places within `nearby_tiles` that are not eligible by age (none known: 1.0).
- `utility = min(cap, bid_base + bid_per_pull * drive * dullness)`; first values 20, 25, cap 45.
- Choice: min of (feared, Manhattan distance, place id). Feared = a held danger report within `fear_tiles`.
- While a live `CURIOSITY` record exists, return its own place (no churn between near places).

## Data (`data/content/strategy/errand_settings.yaml`, one record, in the fingerprint)
`look_ticks: 10`, `rest_ticks: 2400`, the bid numbers, and `options:` rows `{id: visit_building, drive: curiosity, act: look, places: [building], stale_ticks: 4800, reach_base, reach_per_drive, nearby_tiles, fear_tiles}`. All first values unmeasured. A second case (`visit_node`, `places: [node]`) is one more row, no code.

## Steps
1. **Settings.** `content/errand_settings.py` (new), `content/schema.py`, `repository.py`, `matrix.py`, the yaml. Verify: T1.
2. **Step.** `strategy/errand.py` (new, pure): `ERRAND_ACTS`, `errand_end(state, body, project, tick)`, `resting(body, act, place_id, tick)`; `core/strategic.py`: `ObjectiveState.errand_act` (and the canonical dict), `ProjectEnd.PLACE_GONE`, `REFUSED`, ARRIVED docstring; `intelligence.py`: one call beside `_purpose_is_met` (keep the logic out of this file). Verify: T2.
3. **Scorer.** `ai/goals/curiosity_scorer.py` (new), register in `ai/goals/__init__.py`, `GoalKind.CURIOSITY = "curiosity"`; move the profile lookup of `own_land.territory_drive` to a shared `drive_of(body, name)`; add `feared_places(body)` to `danger_reports.py`. Verify: T3, T4.
4. **Scenes** (T4) and docs: ch04 new section 16, the next free divergence number (2.301 is taken by PR #1419; Intentional Gameplay Change), `content_usage_matrix.md`, `registries/mechanisms.yaml` row `errand_step`.

## Registrations for a new goal kind
- `GoalKind` value; `GoalRegistry.register`; `activity_settings.yaml` row `curiosity: {active: 1.0, rest: 0.2}` (load fails without it).
- The act in `ERRAND_ACTS`, if it is a new one.
- Seams other tickets use: `errand_act`, `ERRAND_ACTS`, `errand_end`, `resting(body, act, place_id, tick)`.
- `_MOVING_TARGET_IDS`: **no entry**, because the target id is the place and its position is fixed. A later errand with a constant target id must add one, or the body stands at the first place. T4 pins the second walk.
- Not needed (inspected): `need_pull`/`escalation`, `NEED_PROJECT_KINDS`, `_COMMITTED_INTENTION_ELIGIBLE_KINDS`. Check at implement time: tie order (`"curiosity"` sorts before `"fatigue"`), extractors, goal-choice trace, pinned hashes.

## Durable state, determinism
One new optional field (`errand_act`) and new enum values; a save from before loads unchanged. A tripwire test pins that an ended errand record survives a day of record handling (the planned retention work could drop it). A live errand trimmed for capacity leaves no record, so that place gets no rest. Lifecycle: project records as today (suspension, death, supersede). No RNG, no clock but the tick, total ordering by place id.

## Scope Guards
Not: plans or ambitions; learning places from others; search for an unknown place; own-land or hunger behaviour; acts without a walk; `known_places` writer; drive profile rows (Q4).

## Dependency, AC map
1 -> 2 -> 3 -> 4. AC1 (arrives / never sets out / gone ends): steps 2-3, T4. AC2 (second case by data row): step 1, T5.

## Size
About 11 src files (3 new), 260 src lines; 2 data, 3 docs/registry. Above the ticket's "files 8".

## Anti-Drift Notes
No bid in `strategy/errand.py`. No bare numeric target. Behaviour moves for villagers and merchants: run the whole unit, integration, mechanic_scenarios and tools trees, the @slow tests of touched domains, and a SimQ anchor sample. K-eviction can drop a stale target on the way and read as "gone" (accepted, T2 notes it).

## Rulings (rpg-planner, 2026-12-26; these override anything above that differs)
- Approved at 871f77615. Q1: the `last_seen_tick` rule, no visit record. Q2: `known_places` only until C4. Q3: project records plus the tripwire test; no new `KnownPlace` field. Q4: no drive rows here; the PR body says adventurers do not visit until then.
- Q5: no feared-first sort key and no exclusion. `cost = distance + fear_cost` (tiles, in data) when a held danger report is near the place; eligible when `cost <= reach`; choose by (cost, place id).
- One more scene: a hungry body with a visit in progress eats first and then goes on, or ends the errand, so no visit starves anyone.
- Evidence, one kit: the two new unit files, the scenes, tests/unit/{ai,engine,content}, tests/architecture, mypy, code health, import contracts. CI runs the rest. No SimQ sample, no @slow round (#1093 8024911069). This replaces the wider test list above.
- PR body: Watch: villagers and merchants away from home or work; time with no goal should fall. Wrong if: starvation or deaths outside town rise. Step and first user are one PR.

## Deviations (implementation)

- Acts are a closed enum `ErrandAct` in core, so a row with an unknown act is refused by the catalog schema; a test pins that every act has its function.
- `errand_end` takes (state, body, project); `errand_closed` is the one call in the strategic pass.
- `errand_act` needed a checkpoint field rule, which the plan did not list.
- `drive_of` is in its own module, `engine/body_drives.py`.
- `WAY_CLOSED` is checked only while the body has not arrived.
- `fear_cost` is per option row; dullness counts known places of the row's classes only.
- The node scenes do not show "harvests nothing" for every body (test plan T4): one that cannot use the node ends arrived, one that can is outbid and harvests it.

## Limits

- A walking body (errand or any walk) rethinks every 10 ticks and nothing wakes it when a hostile closes in (probe 2026-12-26: a hunger walk does the same). TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET covers the wake.
- A foe only seen does not weigh on the choice of a visit; only held danger reports do.
- Adventurers do not visit until their drive rows exist.
