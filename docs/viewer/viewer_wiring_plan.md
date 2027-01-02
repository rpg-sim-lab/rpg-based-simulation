---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering, hud, assets]
---

# Godot viewer: how map, HUD, sprites and simulation data connect

Kept by `viewer-planner`. Decisions: rpg-private#2 8299664388 (Godot shows, the simulation decides), 8299684740 (host ubuntu), 8299798406 (prepare first, build later), 8300255602 (seat for setup, one shared core), 8301668278 (live map design, first version). What the map shows and how it is steered is on its own page, `live_map_design.md` (kept by `viewer-designer`); this page does not repeat it. The HUD likewise: `hud_design.md` (kept by `hud-designer`, approved in 8303506388 on the condition that it can be extended and changed without a rebuild), with `hud_picture_list.md` and `hud_references.md`. Nothing here allows building; that starts with the owner's word after milestone 1 of the simulation master plan. "Checked" marks what was tried or read in the code on 2027-01-02; the rest comes from a reading of the older plans.

Steps: (1) play back a finished run; (2) after milestone 2 or 3, the live world with a full HUD; (3) after milestone 5 or later, taking part.

## 1. The shape
Simulation -> review record (one file, JSON lines) -> READER -> world picture of one tick -> MAP and HUD, side by side.
- One input path for both steps: the server already hands out the record of a run that is still going (`/api/v1/observability/history/runs/{run_id}/review-record?offset=`, checked). So step 2 reads the same rows as step 1, only from a growing file. The map websocket is not the base: its event list is always empty (checked, read_model_cache.py). Limit: a record stops at its size cap, about 2 hours live.
- Folders from day one: `viewer/core` (reader, clock, world picture, selection), `viewer/map`, `viewer/hud`, `viewer/art`, `viewer/modes` (thin). Map and HUD never call each other; both know only the world picture and the shared state, which the core owns: clock, LIST of opened things (today always one: creature, event, people, world or building), back list, filters. The map's selection is worked out from the opened thing. A panel is given its thing and its source and fetches nothing itself. Each value has a status: known, not recorded, later believed. This is what allows a second HUD seat later.
- New facts go into the record as added fields (readers ignore unknown ones), made by the RPG seats.

## 1a. One core, many uses (rpg-private#2 8300255602)
- ONE program, ONE drawing core, ONE HUD. After-game review and live game are the same screens; there is no second review UI.
- They differ only in the CLOCK: a finished run is a closed file, a live game is a file that still grows. The clock has: play, pause, step, speed, jump to a tick, and "now" (only when live: stay at the newest tick). A live game can therefore be paused and looked back at; speed above 1 works until it catches up with "now".
- The simulation's own speed is separate: the viewer's pause and speed never touch it.
- Every picture feature uses the same core and adds only a source, a selection or a layer: playback, live, later follow one body, "open this run at this tick" (from a daily report or SimQ finding), two runs side by side, still pictures for a report or a test. None of them may have its own map, colours or sprite table.
- Core = reader, clock, world picture, map, sprite lookup, selection, HUD panels. Modes are thin settings on top. Test for the seat: a new mode adds no drawing code; the same tick from a closed and from a growing file gives the same picture.
- A panel says what it needs; where a source lacks the fact, the panel says "not recorded".
- The web review page stays a work tool and gets no new picture features; new ones go into this core.

## 2. Rules kept from the old plans
1. The viewer shows, it never invents an outcome. 2. Missing rows are shown as a gap, never as a jump. 3. Only ordinary steps are smoothed; birth, death, entering a house snap. 4. Pausing the picture does not pause the simulation. 5. Map owns camera and hover; HUD owns inspector, history, clock controls and the filter switches; what is opened and the filters belong to the core (section 1); moving the camera never opens a panel. 6. First version: the camera never moves by itself and follows nobody (rpg-private#2 8301573963); the selection stays on a dead body. 7. Layers: ground, buildings and resources, bodies, range, selection, effects, HUD. 8. Nothing is told by colour or motion alone. 9. An unknown kind gets a visible stand-in. 10. Beliefs are shown as beliefs.
Dropped: Canvas/PixiJS contest, browser validation, React HUD, the coordinator between two programs.
Working code to follow: frontend/src/lib/reviewRecord/{record,timeline,scene}.ts; same expected results file (tests/fixtures/review_record/timelines_expected.json).

## 3. HUD: what can be shown
| Fact | Step 1 | Needs |
|---|---|---|
| name of kind and people, health, level, gold, goal, out of breath, lodging | ready | - |
| hits, kills, births, deaths, trail, day, counts | ready | - |
| readiness bar (value and gain per tick) | same ticket as the next row, agreed | RPG (rpg-planner) |
| hunger, sleepiness, action, a job that changes | after TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION | RPG (rpg-planner) |
| swing of a blow, skill used | the swing is a running action since #1557; comes with the action row below | RPG (rpg-planner) |
| worn gear, carried items, stats, skills, wounds, stamina | after TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA | RPG |
| XP, trades, quests, changing buildings | not in the record | RPG, when wanted |

## 4. Sprites
- `python -m visual_assets.store export-runtime --catalog-id pilot --release-id rc-0012` gives 116 PNGs and one manifest (checked, works today, 0.5 MB). The viewer pins one release id; the export is generated, never committed or edited by hand.
- Nightly worlds: ground, buildings, resources covered. Creatures: NO species has a figure, there are only role icons. Nine species cover the eight records read: human, goblin, wolf, spider, undead, small_plant_eater, orc, elf, spirit.
- Names (proposal, asset-planner): a figure is `figure.<species>`, the job mark stays `icon.entity.<occupation>`; the viewer builds the key from the recorded name and keeps no table of its own. About one body in six has no job, so the species is the main picture.
- Asset batch 1 (step 1): names and aliases as an extra file of the export; nine still figures, 16x24, one facing mirrored, first the six of `frontier_living_world`; the fight and death marks; one picture per kind of action (today: harvest heavy and light, pick up, loot, paid shift, repair, blow; eating and others follow; the list is data/content/actions/action_rows.yaml), keys `icon.action.<action>`, and `icon.event.<mark>` for events; missing job marks; a new release. The pictures of events and actions are shared with the HUD.
- Asset batch 2 (before step 2): export of several frames (TCK-20261011-VISUAL-ASSETS-BUILD-EXPORTS-FRAME-ONE-ONLY), then walk, strike, hurt, fall; then the other five species, held weapons, effects, bars and buttons. Font: none in the repo, licence needed.
- Shared test values for both clients: the hash that picks a ground variant and the rules for borders. One decision record of the asset store covers the second client; asset-planner writes it when the final plan is ready.
- Adoption and release stay the owner's. Aseprite runs on this host only with a strict local proof.

## 5. Who and in which order
| # | Work | Seat | When |
|---|---|---|---|
| A | role `viewer-planner`, folder ownership, worker rights, architecture record for Godot | lead | setup |
| B | correct the old plans and the held tickets (section 6) | viewer-planner | setup, done |
| C1 | live map design with the owner | viewer-designer (meaning of an act: rpg-designer) | setup, done for the first version |
| C2 | HUD design with the owner | hud-designer | setup, done for the first version |
| C3 | plan and build tickets of map and HUD on one core (section 9) | viewer-planner | setup, done |
| D | hunger, sleepiness, action, job change in the record | rpg-planner (u24) | before the end of milestone 1 |
| E | figures and marks (section 4, batch 1) | asset seats | the owner's word for real art; the map is built with stand-ins until then |
| F | the tickets of section 9 | viewer-planner, workers | build, after milestone 1 |
| G | export for watching on a normal computer | viewer-planner | with F |
Setup = text and tickets only, no game or viewer code. RPG work goes first on the host.

## 6. Older texts (B)
Corrected 2027-01-02 (TCK-20270102-THE-OLDER-RENDER-PLANS-SAY-THAT-GODOT-SHOWS-THE-GAME): the render and art roadmap, the live map milestone plan, the detailed plans (05 and 06 are historical) and the tickets in `todos/watching-the-world/`. Where an older plan and this page disagree, this page wins.
Left to their owners: the frontend and API contracts under `docs/engine/contracts/` (rpg-planner). The ADR of the asset store names a second client as a reason to look again: when the viewer starts to read the export.

## 7. Open questions, asked when they are due, one at a time
1. The system the viewer runs on for watching. (Figure size and what is shown are settled in the map design: 16x24, everything is visible.)
2. What becomes of the live web map and the held web panels (proposal: keep the map as a work tool, drop the panels).
3. Before step 2: export of animation frames from the asset store, a font and its licence.
Seat's own choice, made: GDScript; gdUnit4 if it runs on the pinned engine, otherwise a small script runner. Open: CI time.

## 8. Host test (checked)
Godot 4.8 stable, official build, checksum verified, run without installation. The seats on ubuntu have no graphics card and no desktop: with Xvfb the Compatibility renderer runs on llvmpipe (OpenGL 4.5; Godot asks for 3.3). 1280x720, one 161x106 map picture, MultiMesh squares: 60 FPS with 100 and with 1000 bodies, probably a cap; the screenshot was looked at. Not tested: real tiles and figures, text and panels, sound, the editor, export, long runs. `--headless` draws nothing, so picture tests need the virtual screen.

Nightly review record: two worlds, 7200 ticks, about 4.5 MB plain and 0.4 MB packed each, 62 and 69 bodies.

## 9. The build tickets
`agent-working/tickets/todos/the-viewer-in-godot/`; the order and what one can see after each step are in its SEQUENCE.md. Nine tickets: the core; four of the HUD and three of the map on top of it; a build for a normal computer. Nothing waits for art. Only the running action, the readiness bar, needs, gear and stats wait for record fields.
- **Able to grow** (rpg-private#2 8303506388): the fixed rules F1 to F6 and the ten proofs of the HUD design are acceptance criteria of the tickets. The proofs are tests with invented facts that change lists only. If a panel's code must change, the cut is wrong and is repaired before going on.
- One table in the core gives each people its colour and dot shape, for the map and the HUD's legend. One rule in the core keeps a finished action visible for a moment; the length is a setting.
- The bar and the action are drawn from what the record says: start, planned end and target of the action, value and gain of the bar. The viewer never works out a missing one.
- Measured on a nightly record (frontier_living_world, seed 45, 7200 ticks, every 50th tick): outside, no two bodies shared a tile; inside one building up to 10; 8 of 100 bodies had another directly in front; at most 2 fights hit in one tick.

Sources: [system requirements](https://docs.godotengine.org/en/4.7/about/system_requirements.html), [MultiMesh](https://docs.godotengine.org/en/4.8/tutorials/performance/using_multimesh.html), [command line](https://docs.godotengine.org/en/4.8/tutorials/editor/command_line_tutorial.html), [gdUnit4 action](https://github.com/MikeSchulze/gdUnit4-action).
