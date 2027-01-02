---
status: active
layer: observability
authority: P1
audience: developer
---

# Review record

One file per run that says **where every body is on every tick**: its place, target, movement mode, lodging, gold, hp, whether it is alive, its work and its goal, with marks for arrivals, deaths and fights. The review page, the text timeline and the follow-a-live-run view read it (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE).

The record is an **observation output, not simulation state**. It reads the state before a tick, the state after it and the tick's update, writes nothing to any of them, and is not hashed or checkpointed. Nothing in the simulation reads it. Its clock is the tick; it writes no wall-clock value.

Replay chunks cannot feed it: the kernel emits nothing while the governor is in SURVIVAL. The review record runs on the cause record's per-tick hook (`EventRecorder.observe_causes`), which the kernel calls on every tick, in every governor mode and every observability mode, OFF included.

## Switch, file and settings

- Off by default. On when `OBS_REVIEW_RECORD` (or the `SIM_` or `RPG_` prefixed name) is `1`, `on` or `true`, or with `--review-record` on the `cli` and `serve` commands (the flag sets that value while the command runs and then puts the old value back; each reset of the live server writes its own file).
- The file is `data/runs/<run_id>/review_record.jsonl` (`RunArtifactRepository.resolve_path(run_id, "review_record")`), in the run folder the kernel uses in every observability mode. It is deleted with the run folder.
- With `--replay` the file is in the replayed run's folder. A run id whose folder already holds a record gets `review_record_2.jsonl` (then `_3`, ...); nothing is overwritten.
- One record per kernel: two kernels in one process write two files. It closes at kernel shutdown, or at the size cap.
- Settings in `config/simulation_quality/review_record.yaml`: `keyframe_every_ticks` (100), `size_cap_mb` (200) and `need_step` (5), positive integers. A missing or invalid file, or a run with no folder, raises when the kernel is built, before tick 0.

## Reading it from the server

One read-only route hands out the file from a byte offset, during the run or after it (`docs/engine/contracts/api_protocol_contract.md`, REST). It opens the
run folder and the file without following links, takes the size once and reads only inside it. It serves the first record of a run folder, not
`review_record_2.jsonl`. It does not touch the recorder or the engine; on an unpinned live server its CPU time counts into tick time, as the record's own does.

## Rows

JSON lines with sorted keys. Every row has `seq` (0, 1, 2, ... with no gap when nothing was lost) and `t` (the tick). Within a tick: body rows, then marks, then the tick row (or a key row on a key tick).

| type | when | what it holds |
|---|---|---|
| `header` | first | `schema` (1), `run_id` (the default run id holds the start time and the process id), `seed`, `keyframe_every`, `full_readiness`, `world`: terrain, buildings, nodes and places as they were at the start; `peoples`: every faction of the content catalog, id to name |
| `body` | a body first seen | `id`, `kind`, `occupation`, `max_hp`, `birth_tick`, `parents`, `talent` (the birth rank's name, null with none), `potential` (the kind's points a level and the rank's, each in hundredths of the general points; for people who watch) |
| `key` | after the header (at the start tick, from the state before the first tick), every `keyframe_every` ticks, and after any loss | `mode` and `bodies`: the full fields of every living body, and of a body on its death tick |
| `tick` | every other tick, even with no change | `bodies`: per body id, only the fields that changed; `mode` only when the governor mode changed |
| `mark` | as below | `kind` and its fields |
| `footer` | close | `t`, `seq`, `rows_enqueued`, `rows_written`, `dropped`, `errors`, `write_failures`, `flush_failures`, `keys_forced`, `reason` (`shutdown` or `size_cap`) |

Body fields: `position` and `target` (`[x, y]`, target null with none), `movement_mode`, `lodged_in` (building id or null), `gold`, `hp`, `max_hp`, `alive`, `level`, `faction_id`, `work_kind`, `goal`, `out_of_breath`, `wounds`. `wounds` is the sorted list of the kinds of the body's wounds, one entry per wound (empty with none); how far a wound has healed is not written, so a row changes only when a wound is gained or healed. `out_of_breath` is true while the body holds the body state entered by its stamina: how often a body was out of breath is the number of times it turns true, how long is the number of ticks it stays true, and a key that repeats a true value starts no new spell. `hunger` and `sleep_debt` are the body's needs (0 is none, a higher number a stronger need), rounded down to a multiple of `need_step` (with the default 5, a hunger of 23.7 is written 20, and a row appears only when the rounded number changes). `readiness` is the fill of the body's action bar: it rises as ticks pass, and an act that has a cost spends it. `occupation` is the role as it is now (the `body` row keeps the one at first sight). `action` is null when the body does nothing, else `{action, since_tick, until_tick, target: {sort, number}, what}`: the action row's id, its first and planned last tick, and what of it (left out when empty); it is written when it begins, changes or ends. `readiness` is `[value, gain in a tick]`, the gain being what the bar gained over the last tick (0 after a spend, while it stands, and in the first key); it is written only when the bar leaves the line of the last written pair. **The bar between two rows**: with `value`, `gain` written at tick `w` and the header's `full_readiness`, the bar at tick `t` is `value` if `value >= full_readiness`, else `min(value + gain * (t - w), full_readiness)`; a key row starts the line again. A record without these fields did not record them. `goal` is null with no current project, else `{project_kind, objective_kind, target_body}`: the current project's kind and its active objective's kind and target body (null when the objective has none). A float that is a whole number is written as an integer. `mode` is the governor mode by name (`NORMAL`, `CONSTRAINED`, `DEGRADED`, `SURVIVAL`).

Terrain: `{width, height, names, runs}`, row-major from tile (0, 0); `runs` is a flat list of a name index then a run length; index -1 is a tile with no terrain.

Marks:

- `arrival`: a body not in the state before the tick. `how` is the source the update declares (`StateUpdate.entity_spawn_sources`): `{kind: BIRTH, parents}`, `{kind: AUTHORED_ARRIVAL, rule_kind, rule_id}` or `{kind: RISEN, source_corpse, original_body}`, else `"unknown"`. It is never inferred from place or faction.
- `death`: a body's death record appears (`death_fact`): `cause`, `hazard_kind`, `last_attacker`, `killer` (set only for a COMBAT or DEFEAT death whose attacker was in the state before the tick).
- `gone`: a body alive before the tick, absent after it, with no death record (`removal_fact`): `last_attacker`. Nothing fills `entities_remove` today.
- `fight`: every entity-on-entity combat hit of the tick (`tick_facts.attacks`, the gate's attack rows): `attacker`, `victim`, `outcome` (`hit` or `kill`), `damage`, `normal_attacks` (the ids of the normal attacks of that attacker's ordinary blows that landed) and `skills` (the ids of the skills that attacker struck with), each absent when none and each as the blows landed; an area blow names neither. There is one row per victim a tick: a victim hit by several bodies in one tick is credited to the last attacker (a group's opportunity blow: to its first), with the total damage, and only that attacker's normal attacks and skills are named.

On its death tick a body's changed fields are written as for any body (`hp` 0, `alive` false, at the place it fell); after that tick it gets no field rows. A `gone` body gets none after its mark.

`faction_id` is the content faction the body belongs to (null with none): the body's people. It is a body field, not a `body` row fact, so a change of it would be written on its tick. A reader names it from the header's `peoples`, else by the plain id, and says "people unknown" where there is none, as in every record written before the field. It is not the legacy faction enum the party rules change, which the record does not hold. The archetype is not recorded: it is an untyped property. Both additions are fields a reader may ignore, so `schema` stays 1.

**Forward compatibility.** Readers ignore unknown row types, unknown mark kinds and unknown fields. `schema` goes up only for a change that breaks readers (for example a new shape of `goal`), so a later `trade` or `building` mark is additive.

## Loss and the reader rule

- If a row cannot be queued (the queue is full), or observing a tick raises, the next observed tick writes a full `key` instead of a delta, counted in `keys_forced`. A raise is logged once and counted in `errors`; it never reaches the tick, and it uses up one `seq`.
- A row not queued still uses its `seq`. So a loss shows as a missing `seq`, a missing tick, or both. Marks on a lost tick are lost with it; they show only as that hole in `seq`.
- A `body` row that cannot be queued is sent again on the next tick, so every body keeps its kind; its first `t` is then later than its arrival.
- **Reader rule**: a missing `seq` or tick is a gap. Drop the deltas from the hole to the next key and show a gap, never a jump. **A body missing from a key is gone** (dead or removed), not standing still. After a tick row, a body whose `alive` is false, or which has a `gone` mark, is no longer followed.
- `rows_written` counts rows handed to the file, not rows known to be on disk. A full disk usually fails in the writer thread's flush, not in the write: a failed write is counted in `write_failures`, a failed flush in `flush_failures`, the first of each is logged, and the next observed tick writes a key. **Any failed write or flush means rows may be missing**, even where `rows_written` equals `rows_enqueued`.
- A reader must accept a cut last line and a missing footer: a live run has no footer yet, and a killed run never gets one.
- A run with no tick has only a footer.

## Size cap

The writer thread counts the bytes it writes; when they pass `size_cap_mb` it sets a flag. The simulation thread only reads that flag, at the start of the next tick: when it is set the record writes its footer with reason `size_cap` (the last whole line), counts the rows still queued as `dropped`, and records nothing more for that kernel. The file may pass the cap by the rows written between the flag and that tick.

Closing, at shutdown or at the cap, waits for the writer thread, so on a slow disk it can hold the last tick for up to about 1 s.

At about 100 MB an hour for a live server with about 100 bodies, the default cap ends a live record after about 2 hours. A reader of a live run sees the `size_cap` footer as designed, not as a defect.

## Tick cost and the hash promise

Per tick the record reads about 10 fields per living body, compares them with the last written values, builds one dict and queues it; JSON encoding and the file write happen on the writer thread. Writing to the record counts as tick time, and the governor reads tick time. So **equal state hashes with the record on and off are promised only for pinned or audit runs** (pinned governor, sequential executor, audit mode), which a real-kernel test holds in mode OFF and LIGHT. The cost is measured on a gate world and reported in the ticket's PR.

## Limits

- Buildings and nodes that change after the start are not recorded; the header holds them as they were at the start.
- Goal scores, beliefs, inventory items and trades are not recorded; a change in gold shows, the trade does not.
- The state carries no world id, so the header has none; the run manifest has it.

## Design

- Modules (`src/observability`): `review_record.py` (the observer: `ReviewRecord.open_for`, `observe`, `close`), `review_record_rows.py` (pure: `BODY_FIELDS`, one entry per changing fact, `body_fields`, `goal_of`, `body_facts`, `arrival_how`, `static_world`; the one place that knows where the goal lives), the shared writer `row_file.py` and the death logic in `tick_facts.py`, both shared with the cause record (`cause_record.md`).
- An architecture test checks that the record writes no field of any state it is given and that no decision or simulation module (the ai, cognition, domains, engine, strategy, systems and world packages) imports it.
- A file from a real run is kept for the reader tickets at `tests/fixtures/review_record/frontier_living_world_42.jsonl`.

## Reading a file

- **Watch it:** `make review-page` serves the dev-only page (`frontend/review.html`, no backend); pick or drop the file. It plays the whole world or follows one body, and shows missing ticks as missing.
- **Stills:** `frontend/review-capture/review.stills.ts` writes one PNG per asked tick from the same page (usage in its header; local only).
- **As text:** `tools/rpg_measure/review_record_reader.py` (`tools/rpg_measure/README.md`).

The page and the text reader fold a body's timeline by the same rules; `tests/fixtures/review_record/timelines_expected.json` holds both to the same lines.

Limit (TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY): both load the whole file into memory and are meant for runs of some thousands of ticks. A file near the size cap is too big for them: a 209 MB synthetic one (222,000 ticks, 75 bodies) took 13 s and 2.3 GB of heap to parse under node.

