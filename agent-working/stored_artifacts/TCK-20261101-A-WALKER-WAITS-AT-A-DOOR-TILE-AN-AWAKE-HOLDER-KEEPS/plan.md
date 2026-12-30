---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS
artifact_type: plan
date: 2026-12-30
tags: []
---

# Implementation Plan — TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS

## Summary
When a body's decision is to idle and it stands on a door tile, it walks to the nearest allowed tile. The tile comes from the resting rule's search; the walk is an ordinary stored walk; the decision is the existing last line of the tactical pass. No new number, no new saved field, no kind, role or building name. With no allowed tile the body stays, and the trace counts it.

**Read and accepted by rpg-designer (2026-12-30), all five defaults.** For the recount he adds: the holders of the first question listed by goal, and per world the share of idle bodies without a tile (many of them in urban_political bring the clearance of 2 back to him). The guard stays while its leader is busy there; after that it is an idle body like any other.

## Behaviour
| Body on a door tile | What it does |
|---|---|
| no aim | on its next decision (at most 10 ticks) it walks to the nearest tile at least 2 from every door |
| just served | the aim ends when hunger is below 20; the next idle decision moves it |
| being served, on a shift, gathering, resting awake | stays: it holds an act |
| asleep, collapsed, lodged | stays (designer's point 5) |
| waiting, still hungry, for a tile or a meal | keeps its aim and stays |
| turned away by a full inn | a bed is tested on arrival only; the goal ends, then it sleeps elsewhere by 2.319 or, with no aim, steps aside |
| ringed in | gets a target and pushes nobody. It changes places with a waiter that wants its tile (existing swap), or waits and picks again |
| no allowed tile within the search | stays; counted |

**Why it does not circle.** Only a door tile starts the walk, and the walk ends at least 2 tiles from every door. Off the door the same decision does nothing. A body returns only when a goal sends it to the service, which is an aim that needs the door.

## Decisions
1. **Extend, no second path.** The tile question goes into `rest_tile.py` on `_Elsewhere`. The walk uses `_walk_to`. Neither `wander_destination` (stalemates) nor `lodging.leave_tile` (may pick a door) is used.
2. **No one-tile fallback**, unlike resting: the ruling says at least 2, else stay. A tile one step from a door also leaves the body in the way.
3. **Trigger = door tile** (one step from a building), not "closer than 2". A body that already stands beside the way is left alone.
4. **"Counted"** = a reflex record `STEP_ASIDE` with the fact `tile_found`. It names the decision and changes nothing. The trace is off by default, so the recount switches `OBS_REFLEX_TRACE` on.
5. **An idle guard on its post stays**, or it would circle between post and side tile.

## Steps

### Run 1 — the rule (about 9 files)

#### Step 1 — The tile question
**Files:** `src/engine/rest_tile.py`, `tests/unit/engine/test_rest_tile.py`
**Change:** two public functions beside `rest_tile_for`:
- `on_a_door(state, tile) -> bool`: `not _clear_of(tile, _true_buildings_near(state, tile, HARD_CLEARANCE), HARD_CLEARANCE)` (existing helpers, lines 35-43).
- `tile_off_the_doors(state, entity, purpose) -> Optional[Position]`: build `_Elsewhere(state, entity, here, purpose.project_kind)` (66-92). When the stored navigation target has this same purpose and `allows(target, SLEEP_DEBT.door_clearance)`, return it, so the body does not change its mind each decision. Else return `nearest(here, SLEEP_DEBT.door_clearance)`, or None. No fallback to `HARD_CLEARANCE`.
Update the module docstring: it now serves resting and stepping aside.
**Do NOT touch:** `rest_tile_for`, `may_rest_at`, the data file and its two numbers.
**Verify:** test_plan units 1-6.

#### Step 2 — The name for the trace
**Files:** `src/core/reflex_id.py`, `docs/observability/goal_choice_trace_contract.md`
**Change:** `ReflexId.STEP_ASIDE`, class `ReflexClass.OBJECTIVE_STEP`; widen that class's comment ("walking the current objective, need-first steps, stepping aside when idle"). Add the id and its fact `tile_found` to "Reflex records".
**Do NOT touch:** the schema version, the default of the flag.
**Verify:** `tests/unit/observability/test_reflex_trace.py`; `test_reflex_trace_sites.py` turns green with step 3, so commit both together.

#### Step 3 — The idle decision
**Files:** `src/engine/tactical_objective.py`, `src/engine/tactical.py`, `registries/mechanisms.yaml`, new `tests/unit/engine/test_idle_body_steps_off_the_door.py`
**Change:**
- In `tactical_objective.py`, beside `_walk_to`: `step_aside_update(state, entity) -> Optional[EntityUpdate]`. None means "nothing to say here": the body is not `on_a_door`, is asleep or lodged, or holds an act. An idle task (`ENTITY_ACT` with an empty payload) is not an act, nor is a finished decided task that `_leave` ends. Pass that answer in as an argument, because `_is_decided_task` lives in `tactical.py:130`, which this module must not import. Also None when the stored walk belongs to a live project and does not end on this tile.
- Otherwise bind `purpose = purpose_of(entity, None, OBJECTIVE_WALK_MODE)`, take `tile_off_the_doors`, vet it with `propose_target(entity, tile, state.tick, purpose)`, and return `_walk_to(entity, target, purpose)`. With no tile, return an empty `EntityUpdate`. Both source tests on target writers must pass unchanged; do not add to their allowed lists.
- `tactical.py:355`: ask `step_aside_update` first. When it answers, return it through `note_reflex(state, entity, ReflexId.STEP_ASIDE, (ReflexInput("tile_found", <bool>, None, None),), update)` and `_leave`; else the line as it is today.
- `tactical.py:319-337`: when the role is a guard's and `guard_pos == entity.navigation.position`, remember in a local that the body is on its post, and skip the new question. Regrouping is asked as today.
- `mechanisms.yaml`: bind the two new engine functions under the mechanism that already lists `rest_tile` functions (`attributes_biology`) and `tactical_decision` (line 206).
**Other writers of the navigation target:** the strategic pass (a new goal's place replaces this walk, as wanted); movement (clears it on arrival or after about 6 blocked ticks; the next decision picks again); `clear_orphaned_walks` (leaves purpose "none" alone); lodging (strips a lodger's walk; a lodger is excluded). In one tick the tactical pass writes one update per body.
**Do NOT touch:** `movement.py`, `pipeline_phases/movement.py`, `walk_ownership.py`, `scheduler.py`, any scorer, `building_arrival.py`.
**Verify:** test_plan units 7-17.

**Hand back after run 1** with the list of existing tests that turned red. A test whose body stood idle on a door without meaning to is moved off the door, with a note in the ticket. Any other red test is reported, not edited.

### Run 2 — the scenes (about 5 files, more only for red setups)

#### Step 4 — The crowd at the door
**Files:** new `tests/mechanic_scenarios/test_an_idle_body_leaves_the_door.py`
**Change:** scenes A, C and D of the test plan, through `run_with_control`.
**Verify:** all green, controls as stated.

#### Step 5 — The ring
**Files:** the same scene file
**Change:** scene B. **If a holder or a waiter is stuck, stop.** Report who stands where, who wants which tile and each `wait_count`. Do not tune the setup, the bound or the movement code. By the ruling, changing places then becomes part of this ticket, with its own plan section.
**Verify:** scene B.

#### Scene setups as built
The inn's own tile is walled where a meal must be served from a door; the "who stays" worker works at a building that pays for shifts; scene B runs 166 ticks (twice the slowest first meal) and scene D 240.

### Run 3 — documents and recount (about 5 files)

#### Step 6 — Documents
**Files:** `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md`, the ticket
**Change:** ch04 line 25: a body with no goal stays where it is, unless it stands on a door tile; then the rule in two sentences, with the cases from "Behaviour". ch04 line 37: the search also serves stepping aside, without the one-step fallback. New divergence 2.346, class Intentional Gameplay Change, limits from below. In 2.319 the limit "An awake holder of a door with another goal is not moved" stays true; add a pointer to the new entry.
**Verify:** doc checks; every sentence has a test.

#### Step 7 — Recount (AC4)
**Files:** the ticket only
**Change:** same worlds, seeds and length as q1069 (urban_political 44 and 45, frontier_living_world 44, 7200 ticks), old and new code on the same main. The old table was made before the walking clock, so it is no baseline. Report: the holder table, collapses and deaths by kind, meals served, `STEP_ASIDE` with and without a tile, and how often one body steps aside.
**Verify:** the table stands in the ticket. If the collapse loop remains, the question goes to the owner with the numbers.

## Scope Guards
No queue, no reservation, no serving from more tiles, no push at equal priority, no change to collapse or to who is admitted. No idle wandering in general: off a door, an idle body still stands still. No new data field, saved field or hash version. No run or haste.

## Dependency Map
1 and 2 before 3; 3 before 4 and 5; 6 and 7 after 5. TCK-20261228-RUNNING-COSTS-BREATH shares ch04, the divergence list, `mechanisms.yaml` and possibly other lines of `tactical.py`. The two should not be built at the same time; either order works, the second one merges main first.

## Acceptance Criteria Map
| AC from ticket | Implemented by step(s) | Verified by test |
|---|---|---|
| AC1 table of holders | done (ticket) | - |
| AC2 designer's rule | done (ticket); built in 1-3; the "company" half of point 3 is question 1 | units 1-17 |
| AC3 first scene | 4 | scene A. The "animal the inn serves" does not exist; a goblin takes its place (question 2) |
| AC3 ring scene | 5 | scene B |
| AC4 recount | 7 | table in the ticket |

## Anti-Drift Notes
- The rule reads the body's aim and tile. It never reads who waits, and it names no kind, role or building.
- The search uses remembered buildings, the trigger the real ones. A body beside a building it does not remember may pick a tile near that building's door, then picks again on arrival.
- The end of a decided task (`_leave`) keeps an update's navigation. A body whose meal just ended must get both: the idle task and the walk.
- `wait_count` is not reset by a cleared walk. That is the likeliest reason for a stuck ring; see the investigation.

## Known limits
- An idle body near a town ends 2 to 3 tiles from the doors; a small ring may form there. It blocks no door.
- An aim that arrives and then gives an empty step keeps its tile (question 1).
- A grouped body on a door at the edge of its group's radius could be called back to that door. Not seen in any count; `STEP_ASIDE` per body would show it.

## Questions (answered by rpg-designer: every default stands)
1. **An aim without need of the door that ends on one.** Resting is covered by 2.319. Company names no place today, so it starts no walk. Default: nothing built now, stated as a limit, and the recount shows whether such holders remain.
2. **The animal in AC3.** Inns serve only kinds that keep coin. Default: a human and a goblin eat; a wolf stands among the idle holders.
3. **No tile with 2 tiles of clearance.** Default: stay and be counted, as ruled; not the resting rule's one-step fallback.
4. **What is a service door?** Default: any building's neighbour tile, as in the resting rule, so homes count too.
5. **An idle guard whose post is a door tile.** Default: it stays while its leader works.

## Revert Path
Revert the PR. Nothing saved changes; a stored walk from the rule ends by itself.
