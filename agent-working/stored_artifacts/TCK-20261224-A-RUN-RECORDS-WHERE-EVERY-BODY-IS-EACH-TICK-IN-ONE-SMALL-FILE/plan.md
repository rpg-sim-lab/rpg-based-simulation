---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
phase: open
date: 2026-12-24
tags: []
---

# Plan: TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

Status: revision 2: the design-fit review's five findings (verdict FIT) and rpg-planner-ubuntu's four corrections folded in; for (architecture-reviewer, mode design-fit), then rpg-planner-ubuntu. No code before the planner's yes.
Read at origin/main 9678a43e7. The investigation (stored_artifacts, same id) is the source for size estimates and the reasons; this plan names only what is built.

## What is added, in one line
A second opt-in observer on the per-tick hook the cause record already uses, writing one JSON-lines file per run: a header with the static world, a full frame every N ticks, one changed-fields row per tick, and typed marks (birth, death, fight). It writes no simulation state and nothing reads it inside the simulation.

## Facts this rests on (checked in code)
- `Kernel._phase_observability` calls `EventRecorder.observe_causes(prior, current, update)` before its observability-mode OFF return, and `_tick_once_inner` reaches it with no governor policy test; so it runs every tick, in SURVIVAL and with mode OFF. Replay's `replay_allowed` guards only the replay emits.
- `EventRecorder.for_run(run_id, run_dir=...)` opens the cause record once per kernel (`CauseRecord.open_for`), before the recorder is built, so a raise leaves no thread; `shutdown` closes it through `_close_causes`. The kernel passes `run_dir` (the artifact repository's `<base>/<run_id>`, else the replay folder) even with mode OFF.
- The cause record's writer `_RowFile` (cause_record.py) is a bounded queue (100,000), a `QueueDrainWorker`, a lock, and a footer with `rows_enqueued`, `rows_written`, `write_failures`, `dropped`. Its file name is fixed (`cause_record_<run_id>[_n].jsonl`, next free name), it passes no `flush_fn`, and `QueueDrainWorker` supports one.
- The cause record's switch is a directory setting (`ObservabilityConfig.cause_record_dir()`, env `OBS_CAUSE_RECORD_DIR` or the SIM_/RPG_ prefix); its tuning file is `config/simulation_quality/cause_record.yaml`.
- `tick_facts.attacks(prior, current, update)` yields (attacker, victim, hit-or-kill, damage); the cause record's death logic (`CauseRecord._death`, `_killer`, `_removal`) is private to it.
- Goal: `strategic.projects[current_project_id]` and, in its `objectives`, the one whose `id == current_objective_id` (the pattern information/phase.py uses). `state.current_mode` is a `RuntimeMode` on the state.
- `RunArtifactRepository.resolve_path` maps fixed keys to names; the manifest does not list files.
- A test that lists a run folder's exact files: only the cause record's own test lists its directory (`test_cause_record.py`, its tmp dir). No test lists `data/runs/<run_id>`. The new file goes in the run folder, so the cause record's listing is unaffected.

## Design

### Modules (all under src/observability; none imports src/api, decision code imports none of them)
1. `row_file.py` (new): `RowFile(path_factory, queue_size, log_label, flush_each_drain)` — the cause record's `_RowFile` moved out unchanged in behaviour, with the four things that were fixed made arguments. `push(data) -> bool`, `close(footer)`. When `flush_each_drain` is set it passes `flush_fn=file.flush` to the drain worker, so a reader of the open file sees whole lines up to a recent tick. The cause record builds it with its current name rule, size and label, and no flush: its file is byte-for-byte the same (criterion 8 and a byte test on a fixed run).
2. `tick_facts.py` (existing, grows): `death_fact(prior, current, eid) -> Optional[DeathFact]` and `removal_fact(prior, current, eid) -> Optional[DeathFact]` (a body gone from `current` that was alive in `prior`), moved out of `CauseRecord._death/_killer/_removal`; a frozen `DeathFact(body_id, tick, cause, hazard_kind, last_attacker_id, killer)` typed record (`last_attacker_id` is the death record's last body to take hp; `killer` is set only for a COMBAT or DEFEAT death, with that attacker's identity, as the cause record does today). The cause record calls them and builds its own rows from them, unchanged.
3. `review_record.py` (new): `ReviewRecord`, the observer.
   - `open_for(run_id, run_dir) -> Optional[ReviewRecord]`: None when the switch is off; raises when it is on and cannot start (settings missing or invalid, no run_dir), before any thread starts, as the cause record does.
   - `observe(prior, current, update) -> None`: never raises into the tick (a raise is caught, counted as `errors`, and forces a key row next).
   - `close(reason="shutdown") -> None`: writes the footer; never raises.
4. `review_record_rows.py` (new, pure): the row shapes and the per-body field read, so the reader ticket and tests use one definition.
   - `body_fields(entity) -> dict`: position, target, movement_mode, lodged_in, gold, hp, max_hp, alive, work_kind, goal.
   - `goal_of(entity) -> Optional[dict]`: `{project_kind, objective_kind, target_body}`; the ONE function that knows where the goal lives (the cognition rework may move it).
   - `static_world(state) -> dict`: terrain run-length coded with its terrain names, buildings, nodes, places.
   Floats that are whole numbers are written as integers.
   This module is the writer's own definition and the tests' oracle. Readers outside src (the text timeline, the page) read the doc, which is the shared definition, and import nothing from src.
   A change to the goal's shape (the cognition rework) raises `schema`, so readers can tell old files from new.

### Wiring (the only edits outside the new modules)
- `EventRecorder.for_run`: also `ReviewRecord.open_for(run_id, run_dir)` (before the recorder is built, like the cause record); `observe_causes` also calls `review.observe`; `_close_causes` also closes it. No new kernel hook, no kernel edit.
- `ObservabilityConfig.review_record_enabled()`: env `OBS_REVIEW_RECORD` (and the SIM_/RPG_ prefix), read as `cause_record_dir()` is. Off unless set to 1/on/true.
- `cli` and `serve` commands: `--review-record` sets that env value for the process before the kernel is built (one line each in src/cli/entry.py), so the live server's resets each get their own file too.
- `RunArtifactRepository.resolve_path`: key `review_record` -> `review_record.jsonl`.
- Settings: `config/simulation_quality/review_record.yaml` with `keyframe_every_ticks` (100) and `size_cap_mb` (200), validated like `cause_record.yaml` (positive integers; a bad file refuses to start). A separate file: the two records are switched and tuned apart, and a shared file would make the cause record refuse to start over a review-record typo.

### Rows (JSON lines, append only; every row has `seq` (+1 each) and `t` (tick); key order sorted, as the cause record)
- `header`: `schema` (1), `run_id`, `seed`, `world_id` if the state has one, `keyframe_every`, `world` (static_world).
- `body`: once per body, when first seen: id, kind, occupation, max_hp, birth_tick, parents (`lifecycle.parent_a/b_entity_id`).
- `key`: every living body's full `body_fields`, plus `mode`. The first row after the header is a key at the prior state's tick (tick 0 on a fresh run), then every `keyframe_every` ticks, and after any loss.
- `tick`: one per observed tick: `{body_id: {changed fields}}` (possibly empty), plus `mode` when `state.current_mode` changed. On its death tick a body's changed fields are written as for any body (place, hp 0, alive false), so the page knows where it fell and criterion 3 covers that tick; after that tick it gets no field rows. A `gone` body gets no field rows after its mark.
- `mark`:
  - `arrival` for a body not in prior, with `how` from `update.entity_spawn_sources[id].kind` (typed `SpawnKind`: BIRTH with parents, AUTHORED_ARRIVAL with rule kind and id, RISEN with source corpse and original body), or `"unknown"` when the update names no source. Camp, raid, boss, calamity and risen bodies all arrive through entities_add, so "birth" alone would be wrong.
  - `death` (from `death_fact`: cause, hazard_kind, last_attacker, killer).
  - `gone` for a body in prior, alive there, and absent from current with no death (from `removal_fact`). Nothing in src fills entities_remove today, so one mark kind and one unit test.
  - `fight` (from `tick_facts.attacks`: attacker, victim, hit or kill, damage).
- `footer`: last tick, rows enqueued/written, `dropped`, `errors`, `write_failures`, `keys_forced`, `reason` (`shutdown` or `size_cap`).

Forward compatibility: readers ignore unknown row types, unknown mark kinds and unknown fields; `schema` goes up only for a change that breaks readers. So a later `trade` or `building` mark is additive.

Order within a tick: marks, then the tick row (or a key row on a key tick). One `seq` counter, kept by the observer; a row not queued still uses its `seq`, so the hole shows.

### Loss rule (criterion 5, 7)
- A `push` that returns False, or a raise in `observe`, sets `force_key`; the next observed tick writes a full key instead of a delta. `keys_forced` is counted.
- A reader treats a missing `seq` or tick as a gap: it drops deltas from the hole to the next key and shows a gap, never a jump. The reader is the review ticket's; this ticket's round-trip test holds the rule.
- Write failures happen on the writer thread and are counted in the footer only (stated in the doc).

### Size cap (criterion 9)
The writer thread counts the bytes it writes (JSON encoding stays on the writer thread, out of the tick) and sets a flag when the count passes `size_cap_mb`. The observer reads the flag at the start of each tick; when set, it closes with reason `size_cap` and observes nothing more for that kernel. The file may pass the cap by the rows still queued when the flag was set; the doc says so. At about 100 MB an hour on a live server, the default 200 MB cap ends a live record after about 2 hours; the doc says so, so the live-follow ticket reads the `size_cap` footer as designed, not as a defect.

### Durable record: key, lifecycle, readers
- Key: one file per run, `data/runs/<run_id>/review_record.jsonl` (`resolve_path` key `review_record`); a reset of the live server gives a new run id and a new file.
- Lifecycle: opened at kernel construction when the switch is on; written every tick from the hook; closed at kernel shutdown or the size cap; deleted with its run folder (RetentionManager). Not simulation state, not hashed, not in checkpoints; the clock is the tick, no wall-clock value.
- Readers: the review page, the text timeline and the follow-a-live-run ticket (all later, read-only, outside src/ simulation code). Nothing in the simulation reads it.
- Functions called from outside the new modules: `ReviewRecord.open_for/observe/close` (EventRecorder only), `ObservabilityConfig.review_record_enabled` (ReviewRecord, cli), `RowFile` (both records), `death_fact(prior, current, eid)` / `removal_fact(prior, current, eid)` (both records), `review_record_rows.*` (the writer and tests; pure; readers use the doc).

## Tick cost
Per tick: one read of ~10 fields per living body compared with the last written values (held in the observer), one dict built, one queue push; JSON encoding happens on the writer thread. The cost counts as tick time and the governor reads it, so equal hashes are promised only for pinned or audit runs (stated in the doc). Criterion 10 measures it.

## Tests
- Criterion 1: real kernel, pinned (as `test_cause_record.py`'s hash test), modes OFF and LIGHT: per-tick canonical hash equal with the record on and off.
- Criterion 2: governor held in SURVIVAL for some ticks (the pinned governor helper set to SURVIVAL): a tick row for each, and the mode change in the rows.
- Criterion 3: a real run; from every key, applying deltas gives for every tick the field values `body_fields` reads from that tick's state.
- Criterion 4: staged birth, hazard or hunger death, and kill (the worlds the chronicle route test uses): one mark each, with cause or killer; the death tick's row has place, hp 0 and alive false.
- Arrivals: a birth (`how` BIRTH with parents) and one other arrival (an authored arrival) staged; an add with no spawn source gives `unknown`.
- Gone: a unit test with a body removed alive gives one `gone` mark and no later rows for it.
- Criterion 5: a full queue (a RowFile with queue_size 1 and a stalled writer) and a raise (an observer patched to raise once): the run goes on, the footer counts, a `seq` hole, then a full key.
- Criterion 6: a second process reads whole lines while the run goes (flush); two kernels in one process write two files; no thread left after shutdown.
- Criterion 7: switch off: no file, no thread.
- Criterion 8: the cause record's tests unchanged, plus a byte-equal check of its file on a fixed short run before and after the writer move.
- Criterion 9: the observer architecture test lists the new modules (no state writes; no decision import).
- Size cap: a tiny cap gives footer `size_cap` and nothing after it.
- Criterion 11: a small file from a real run committed as a fixture (only what the reader tickets need).

## Measurement (criterion 10, PR body)
One gate world of about 100 bodies, pinned, record on and off, same ticks: tick cost mean and p95 in ms, MB per 1,000 ticks, share of ticks missing. If the added mean cost is above 2% of the tick, I say so and ask rpg-planner before merge. Run through the host queue rules for ubuntu (my own plain job, under 60 min and 2 GB).

## Docs
`docs/observability/review_record.md` beside `cause_record.md`: rows, loss rule, switch, settings, size, tick cost, the pinned-only hash promise, and the limit that buildings and nodes changed after the start are not recorded. One line in `cause_record.md` that its writer is shared.

## Out of scope
As in the ticket: no page, route or text timeline; no goal scores, beliefs, items or trades; no later building or node changes; no change to replay, the event recorder's events, emitted events, or simulation and decision code; not on by default.

## Open for the reviewers
1. Shared writer as a module in src/observability (not src/platform): both users are observers. Fine?
2. `death_fact` moves into `tick_facts` as a typed record; the cause record keeps its row shapes. Fine?
3. A separate settings file (reason above) rather than the cause record's.

## Approval and its points (rpg-planner yes, relayed by rpg-planner-ubuntu, 2026-12-24, on revision 2)
1. Cap: the footer (reason `size_cap`) is still the last row and a whole line; rows still queued at that moment count as dropped. The simulation thread only reads the writer's "stopped" flag.
2. After a loss, the next key lists every body then present; the doc's reader rule says a body missing from a key is gone, not standing still.
3. An arrival with no typed source is `unknown`; never inferred from place or faction.
4. Commit order: first the writer move and the death logic move to tick_facts (cause record tests unchanged, its file byte-equal), then the recorder. Same PR.
5. The real-kernel test uses at least two kinds, one of them not a person, for the arrival, death and movement rows; the control is the switch off.
6. The plan and the design-fit result go in the PR body.
If the added mean tick cost is above 2%, rpg-planner-ubuntu is told before the PR asks for a merge; rpg-planner decides.

## Deviations
- Commit 1: `removal_fact` does not require the body to be alive in `prior`. The cause record writes a REMOVED row for every body gone with no death record, alive or not, and only its `removed_alive` counter reads alive; keeping the output identical needs the wider rule.
- Commit 1: `DeathFact.killer` is set only when the attacker is in `prior`. The cause record's fallback to an attacker it saw on an earlier tick is its own memory, so it stays in the cause record.
- Commit 1: `RowFile` also takes `byte_cap` (default None) and exposes `bytes_written` and `stopped`, as the dispatch asked; nothing reads `stopped` yet.
- Commit 2: `RowFile.close` takes `discard_queued`; the review record's size-cap close uses it, so the rows still queued count as `dropped` (approval point 1) and the footer stays the last whole line.
- Commit 2: a `key` row also holds a body on its death tick (alive false, hp 0), as a tick row would; the plan said "every living body". Without it a body dying on a key tick would have no row with the place it fell. The reader rule is unchanged: a body missing from a key is gone.
- Commit 2: within a tick the order is body rows, then marks, then the tick or key row (the plan named marks then the tick row; a new body's `body` row comes first so a mark never names an id the reader has not met).
- Commit 2: the header has no `world_id`: the state carries none (the plan said "if the state has one"); the run manifest has it. The doc says so.
- Commit 2: a raise in `observe` also uses up one `seq`, so the hole shows as a missing seq as well as a missing tick.
- Commit 2: the death mark's `killer` is the attacker's id only (the body row gives its kind); `gone` carries `last_attacker`.
- Commit 2: the real-kernel arrival is a staged wolf pregnancy due at the first births check; the death is the world's own first death in 40 ticks (a staged starving body at 1 hp did not die within the run: the starving drain is slow by design). The staged hazard, hunger and combat deaths are the unit test's.
- Commit 2: `EventRecorder.for_run` closes an already open cause record when the review record refuses to start, so a raise still leaves no thread.
- Commit 2: the criterion-11 fixture was written with `keyframe_every_ticks` 20 (keys at 0, 20, 40 in 40 ticks), not the shipped 100, so the reader tickets get more than one key in a small file.

## Review notes folded (rpg-planner-ubuntu, review of fc38caa95)

- The shared writer counts failed flushes; a record that flushes each drain carries `flush_failures` in its footer (the cause record does not flush each drain, so its footer is unchanged). A new failed write or flush makes the next review row a key.
- A refused `body` row is sent again on the next tick.
- Tests added: flushes failing for a while; a refused body row coming again (two kinds); a run that raises then shuts down; the cause record closed when the review record refuses to start; two short runs writing the same rows.
- Doc lines: default run id, cut last line and missing footer, one fight row per victim, marks lost with a lost tick, the replay folder, the `_2` file, closing can hold the last tick about 1 s.
- The import scan covers the ai, cognition, domains, engine, strategy, systems and world packages.
