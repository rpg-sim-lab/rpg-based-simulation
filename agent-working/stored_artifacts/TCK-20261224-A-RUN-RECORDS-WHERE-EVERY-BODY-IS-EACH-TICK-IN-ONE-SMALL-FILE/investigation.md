---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
phase: open
date: 2026-12-24
tags: []
---

# Run review tool: investigation (2026-12-24)

For rpg-planner. Read at origin/main 69ff85707; no simulation, test or `src` import was run. Owner decision: #1093 8028699356.
Labels: [I] inspected in the code. [E] estimated by arithmetic. [N] not checked.

## 1. Short answer
- Record a small delta file with a **sibling of the cause record**, on the hook that already runs every tick. It shares the cause record's file writer. It is not a new mechanism.
- Build **completed runs first**, with a format a live reader can tail. Add live mode as a later, separate ticket.
- Recording is **opt-in**: a flag on the `cli` and `serve` commands. A live server writes about 100 MB an hour [E], so it also needs a size cap.
- Marks (birth, death, fight) come from **typed state and the tick's update**, not from events (section 4).
- The agent reads the file with a small standard-library script. Stills come from the same page.

## 2. The hook: every tick, headless and live
- `Kernel._phase_observability` runs right after the new state is applied (kernel.py:779-790). Its line 957 calls `EventRecorder.observe_causes(prior, current, update)` before the "mode OFF" return at 958. So it sees the final state of every tick, with or without events, in every mode. [I]
- Event listeners do not: they are called only `if generated_events` (kernel.py:1044). [I]
- `EventRecorder.for_run` opens the cause record once per kernel (event_recorder.py:77-83); `shutdown` closes it (425-431). [I]
- Headless: `_run_cli` builds a `Kernel` and shuts it down in `finally` (cli/entry.py:240, 263). [I]
- Live: `V2EngineManager._build` builds the same `Kernel` (engine_manager.py:140), the loop calls `tick_once` (301), and `stop` calls `kernel.shutdown` (265). A reset stops, then builds a new kernel, so it gives a new run id and a new file. **The live server goes through the same hook.** [I]
- The first observed tick is 1. Tick 0 is its `prior`, so the first keyframe is written from `prior`. [I]
- **Governor in SURVIVAL: the hook still runs.** rpg-planner-ubuntu found that replay chunks lose every SURVIVAL tick (`replay_allowed=False`; its trace, not repeated here). I checked the hook: `_tick_once_inner` calls `_phase_advancement` with no policy test (456), that calls `_phase_observability` (790), and 957 has no mode or policy test. `replay_allowed` guards only the two replay emits (654, 1115). [I]
- Recording time counts as tick cost (advancement phase), and the governor reads tick cost. So in a run that is not pinned, a slow recorder could push the run towards SURVIVAL and change it. "Equal hashes" can be promised only for pinned or audit runs. This is one more reason for opt-in and for a measured cost. [I for the path, N for the size]
- Nothing in the decision layer calls or imports this. An architecture test already holds that for the cause record. [I]

## 3. Can it share the cause record's writer? Yes, with four changes
`_RowFile` (cause_record.py:118-160) is a bounded queue, a drain thread and a footer of counts. [I]

| Question | Finding |
|---|---|
| Can it drop rows? | Yes, when 100,000 rows wait (cause_record.py:67; queue.py:43-48). One row per tick makes that very unlikely [E], but not impossible. |
| Is a drop silent? | Not to the caller: `push` returns False at once, and the footer counts it. A failed write is known only later, on the writer thread. |
| Can a reader tail it? | Not well today. The file has default buffering and `_RowFile` passes no `flush_fn`, so rows arrive in blocks and the last line can be half a line. `QueueDrainWorker` already supports `flush_fn` (queue.py:98, 152-157). |
| Before the footer exists? | The bytes are readable, but the cause record's reader refuses a file with no footer. A review reader must accept "no footer" and label it "still running, or not closed". |
| Close | `stop()` joins for 1 s only (queue.py:122-126). A slow disk could lose or reorder the last rows. A sequence number shows it. |

Changes needed:
1. Move `_RowFile` to its own module with path, queue size and log label as arguments. Now the `cause_record_` name and the size are fixed in it. The cause record's output must stay the same.
2. Flush after each drain, as an option.
3. Every row carries `seq` (+1). A hole in `seq` is a loss, whatever caused it. A reader ignores deltas from the hole to the next keyframe and shows a **gap**, never a jump.
4. When `push` fails or `observe` raises, the next row is a full keyframe. So the file repairs itself.

This keeps direction 1 (own writer; no event-recorder backpressure or replay-buffer drops; loss is recorded).

## 4. Fields
| Need | On the state today [I] | Note |
|---|---|---|
| position | `navigation.position` | floats; write whole numbers as integers |
| kind | `kind` (species id), `identity.occupation` | written once per body |
| alive | `combat.alive` | a dead body stays in `entities`. The ubuntu chronicle plan says nothing writes `entities_remove` today. Stop writing a body after its death row. |
| target | `navigation.target` | a coordinate, not a building id |
| movement mode | `navigation.movement_mode` | the default is WANDER, so WANDER may mean "no mode set" |
| lodging | `navigation.lodged_in` | building id |
| gold | `inventory.gold` | |
| goal | `strategic.current_project_id`, `current_objective_id` | these are **ids**. Look up `projects[id].kind` and the active objective's `kind` and `target_entity_id`, and write those. The live inspector shows the raw objective id. |
| action | `task.work_kind` | |
| hp | `combat.hp`, `combat.max_hp` | write both; the view makes the fraction |

**Where I disagree with direction 3 (marks from events).**
- Events are absent with observability OFF, and kill, birth and trade events are absent when `ENABLE_PUSH_EVENT_SHAPERS` is not ON or a shaper raises (kernel.py:958, 990-1004). A saved `simulation_events.jsonl` can also have dropped INFO rows.
- Events are made after line 957, so event marks need a second hook.
- The typed facts are at the hook already: `lifecycle.death_record` (cause, last attacker, hazard), `lifecycle.parent_a/b_entity_id`, and `tick_facts.attacks(prior, current, update)` (hit or kill, damage), which the run ledger and cause record share. `body_died` itself is built from `death_record`, and the chronicle plan falls back to it when a cause comes late.
- So marks are written from those. The death logic in `CauseRecord._death` moves to `tick_facts` and both records call it.
- `chronicle_rows.py` stays the one place that turns **events** into rows. This tool does not call it, so neither ticket waits for the other. Trades are not a mark in v1; a change in gold shows.

Static world: the header holds terrain (run-length coded, with terrain names), buildings, nodes and places, read from the first state. So the file is self-contained: no 0-tick compile and no server. `StatePresenter.present_map/present_static` (state_presenter.py:355, 390) make the same shapes, but observability code does not import `src/api` today, and should not start. Limit: later changes to buildings or nodes are not recorded.

## 5. What exists already
| Thing | Does it do this? |
|---|---|
| Replay chunks | No: every tick in governor SURVIVAL is missing (ubuntu's finding), and SURVIVAL starts on wall-clock cost, so two runs of one seed can lose different ticks. Updates only, with no kinds, buildings or regions. |
| `tools/rpg_measure/three_view_review.py` + `replay_reader.py` | **Partly. It is a reader of replay chunks and draws one body's route, a timeline and a decision ledger as static HTML.** The itinerary ticket says "No reader exists"; that is out of date. It has no whole-world view and no playback, and `replay_reader.py` has no check for missing ticks. |
| Cause record | Why bodies die, eat and starve; no positions. |
| Live map feed | `present_entity_slim`: position, hp, level; no target, goal or mode. No history. |
| `history_query`, `/history/runs/...` | Manifests, cognition snapshots, diffs, features, patterns; no positions. |
| `run_report` | A markdown summary. |
| `src/rendering` | PNG of one state, standard library only. Needs a full state and has its own colours: a second drawing component. |
| Time travel, spatial snapshots | No such code found. |

## 6. Where files live
- Run files are in `data/runs/<run_id>/`. The manifest does **not** list files: `RunArtifactRepository.resolve_path` maps fixed keys to names (artifact_repository.py). So add the key `review_record` -> `review_record.jsonl`. [I]
- With mode OFF there is no manifest, but `for_run` still gets a `run_dir` (the replay folder, kernel.py:242-246). [I]
- `RetentionManager` keeps normal runs 7 days, failed ones 30; only a CLI command calls it. [I]

## 7. Drawing component
- Drawing is inside React effects in `frontend/src/hooks/useCanvas.ts`: terrain once (44-96), bodies and objects on each change (99-350). `GameCanvas.tsx` holds pan, zoom and minimap. [I]
- Selecting a body turns on fog: with a selection but no full record, **everything is hidden** (124-127). A one-body view needs fog off.
- Bodies would look nearly the same: `KIND_COLORS` has no `human`, and the server never sends `state`, so the ring is always grey (liveMapEntities.ts `wireToSlim`). The review view should colour the ring by dead, fighting or goal.
- Extraction: pure functions `drawTerrain`, `drawObjects`, `drawBodies`, `drawFocus` (trail, target line) and `drawMarks` in one `frontend/src/lib/worldDraw.ts`, taking a plain scene record. `useCanvas` calls them. `drawPlaces` in `lib/placeMarks.ts` already has this form.
- This is also the cut the PixiJS comparison needs: same scene in, other pixels out, same recorded file.
- The on-hold ticket THE-MAP-FOLLOWS-ONE-BODY can later reuse the trail and follow code.

## 8. Serving a completed run
| Option | For | Against |
|---|---|---|
| **A. Static page opens the file (picker or drop)** | no server, route or API key; Playwright can set the file, so the agent uses the same page | the person picks the file |
| B. Route on the history API | opens by run id | needs a running server, which also runs a simulation; the route list is pinned by a test |

Take A first. Pattern: the dev-only pages (`rehearsal-map.html`, served by plain Vite with no backend; Vite builds only index.html). Live mode adds B, and then completed runs can use it too.

## 9. Agent version
- Cheapest: text only. A standard-library reader (like `cause_record_reader.py`) prints one body's timeline. It imports nothing from `src`, so it needs no host slot for a simulation.
- Stills: a local Playwright script opens the page at given ticks and saves PNGs, as `rehearsal-capture/map.capture.ts` does. Playwright is already a dev dependency. Do not use `src/rendering`: that would be a second drawing.

## 10. Size and cost
- Change rates come from one saved run with 57 bodies (700 ticks read, October code): per tick 24 bodies moved, 9 targets, 2.3 modes, 1.4 work kinds, 1 objective and 0.6 hp changes. Scaled to 100 bodies.
- Made-up rows at those rates, a keyframe every 100 ticks: **about 1.4 MB per 1,000 ticks** (0.13 MB of it keyframes); about 0.3 MB zipped. Every body moving on every tick: about 4 MB. [E]
- So 5,000 ticks is about 7 MB. The lead measured 249 MB of replay chunks for a run that long. The header adds under 0.1 MB. [E]
- Live server: at most 20 ticks/s, so up to about **100 MB an hour, 2.5 GB a day** [E]. /mnt/data here has 15 GB free now.
- Tick cost: one compare of about 10 fields per body, so probably well under 1 ms for 100 bodies [E]. The recorder ticket measures it.

## 11. On by default?
| | On by default | **Opt-in (recommended)** |
|---|---|---|
| Good | every run can be reviewed later | gate, tests, sweeps and measurement arms do not change; no disk growth |
| Bad | every test and gate kernel starts a thread and writes a file; measurement arms change | a run started without it cannot be reviewed; a second run gives the same result only if both are pinned or audit runs |

Switch: one setting, read as the cause record's is, plus `--review-record` on `cli` and `serve`. Look again after the measured cost.

## 12. Completed only first, or both at once?
Completed first gives both views, the agent text and stills, and tests the format. Live then adds:
1. a read-only route that returns whole lines from a byte offset, plus "closed" or not;
2. page polling, "follow the newest tick", and rewind while it grows;
3. finding the current run id, and moving to the new file after a world reset;
4. limits for a long run (the page must not hold a day of ticks in memory).

About a third of the whole work [E]; most risk is in 3 and 4. Doing both at once puts `src/api`, `src/observability` and `frontend` in one review, for no gain in the format. The recorder already flushes, numbers rows and has the cap, so live mode does not change the file.

## 13. Risks and open questions
- The cognition rework may rename project and objective fields. Keep the goal read in one function.
- World maps are up to 221 x 121 tiles in the worlds I read; the canvas redraws every body per step, which should be fine at 100 bodies [N].
- Does any test list the exact files of a run folder? [N]
- Is `three_view_review` wrong on runs with missing ticks? It loses the SURVIVAL ticks and does not say so. Worth a small ticket; none drafted.
- Owner questions: see the report.

## 14. Tickets
1. TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
2. TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY (after 1)
3. AMENDMENT-TCK-20261123-AN-ENTITY-ITINERARY.md: text for the existing ticket (after 1; side by side with 2)
4. TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING (after 2)
