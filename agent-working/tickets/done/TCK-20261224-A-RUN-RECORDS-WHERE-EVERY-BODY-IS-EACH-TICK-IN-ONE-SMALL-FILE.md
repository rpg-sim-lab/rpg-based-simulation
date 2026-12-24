---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
phase: done
date: 2026-12-24
tags: [observability, reporting]
---

# TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

## Title
A run writes where every body is, each tick, to one small file (the review record)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 12; src 151-400; layers 2

## Request Summary
Owner decision, #1093 8028699356: a run review tool is built first. This is part 1, the file that every view reads.

Replay chunks cannot feed it: they lose every tick the governor spends in SURVIVAL, because the kernel then emits nothing (found by rpg-planner-ubuntu). SURVIVAL starts on wall-clock cost, so two runs of one seed can lose different ticks.

Suggested seat: rpg-implementer-ubuntu-2, planned with rpg-planner-ubuntu.

## Scope
1. **Observer.** `src/observability/review_record.py`, a sibling of `cause_record.py`. It is called every tick from the same `EventRecorder` hook (`observe_causes`, kernel.py:957), and closed by the same shutdown. That hook has no governor or observability-mode test, so it runs in SURVIVAL and with mode OFF. Keep it so.
2. **Shared writer.** Move `_RowFile` out of `cause_record.py` to its own module, with path, queue size, log label and "flush after each drain" as arguments. The cause record's file must not change.
3. **Rows** (JSON lines, append only; every row has `seq`, +1 each):
   - `header`: schema version, run id, seed, world id if known, keyframe interval, and the static world: terrain (run-length coded, with its terrain names), buildings, nodes, places.
   - `body`: once per body: id, kind, occupation, max hp, birth tick, parents.
   - `key`: all fields of every living body. First row after the header (tick 0, from the prior state), then every N ticks.
   - `tick`: one row per tick, only the fields that changed. A tick with no change still has a row.
   - `mark`: `birth`, `death` (cause, hazard, last attacker), `fight` (attacker, victim, hit or kill, damage).
   - `footer`: tick, counts, `dropped`, `errors`, `write_failures`, and why it closed.
4. **Fields per body**: position, target, movement mode, lodged_in, gold, hp, max hp, alive, work kind, and goal. Goal = the current project's kind plus the active objective's kind and target body, not the raw ids. Read the goal in one function: the cognition rework may move it.
5. **Governor mode**: write `state.current_mode` when it changes. Bodies decide less often in SURVIVAL, and a viewer should see why.
6. **Marks come from typed state and the update**, not from events: `lifecycle.death_record`, a body that was not there before, and `tick_facts.attacks`. Move the cause record's death logic to `tick_facts`; both records call it.
7. **Loss is never silent.** If a row cannot be queued, or observing raises, the next row is a full `key`. A missing `seq` or tick is a loss, whatever caused it.
8. **Switch: off by default.** One setting, read the way the cause record's is, plus `--review-record` on the `cli` and `serve` commands. File: `data/runs/<run_id>/review_record.jsonl`, with a `review_record` key in `RunArtifactRepository.resolve_path`.
9. **Size cap**, a setting: at the cap the recorder writes a footer with reason `size_cap` and stops. The keyframe interval and the cap live in a config file, not in code.
10. A short doc beside `docs/observability/cause_record.md`: rows, loss rule, switch, size, tick cost.

## Out of Scope
- Any page or drawing, any API route, and the text timeline (their own tickets).
- Goal scores, beliefs, inventory items, trades. A change in gold shows; the trade itself does not.
- Buildings or nodes that change after the start.
- Any change to replay chunks, the event recorder, emitted events, or simulation and decision code.
- Recording by default.

## Acceptance Criteria
1. Real-kernel test, mode OFF and mode LIGHT: the state hash of every tick is equal with the record on and off (a pinned run, as in the cause record's test).
2. Real-kernel test: the governor is held in SURVIVAL for some ticks. The file still has a row for each of them, and shows the mode change.
3. Round trip on a real run: replaying the deltas from any keyframe gives, for every tick, the same field values as the state did.
4. A staged birth, a hazard or hunger death and a kill each give one mark, with the cause or the killer.
5. A full queue and a raised error each give: a run that goes on, a count in the footer, a hole a reader can find, and a full `key` as the next row.
6. While the run is going, another process can read whole lines up to a recent tick (flush test). Two kernels in one process write two files. No thread is left behind.
7. With the switch off: no file, no thread.
8. The cause record's own tests pass unchanged.
9. The observer architecture test covers the new modules: they write no state, and no decision code imports them.
10. The PR body reports, from one gate world of about 100 bodies: tick cost with and without the record (mean and p95, in ms), MB per 1,000 ticks, and the share of ticks missing. If the added mean cost is above 2% of the tick, say so and ask rpg-planner before merge.
11. A small file from a real run is committed as a test fixture for the other tickets.

## Related Tickets
- TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY (reads the file)
- TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER (reads the file)
- TCK-20261224-THE-REVIEW-PAGE-FOLLOWS-A-RUN-THAT-IS-STILL-GOING (reads the file while it grows)
- TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES (the cause record)
- TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES (keeps its own event rows and store; neither waits for the other)
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE

## Related Docs
- docs/observability/cause_record.md
- docs/engine/kernel.md
- docs/core/state.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE/investigation.md

## Related Code Areas
src/observability/cause_record.py, event_recorder.py, queue.py, tick_facts.py, config.py, reporting/artifact_repository.py; src/engine/kernel.py (954-959); src/cli/entry.py

## Assumptions / Open Questions
- Size, estimated not measured: about 1.4 MB per 1,000 ticks at 100 bodies, up to about 4 MB if every body moves on every tick.
- Recording time counts as tick cost, and the governor reads tick cost. In a run that is not pinned, a slow recorder could change the run. So equal hashes are promised only for pinned or audit runs, and the cost is measured (criterion 10).
- One settings file or the cause record's: the plan decides.
- To check: does any test list the exact files of a run folder?

## Durable state, lifecycle and clocks
One file per run, written only by the recorder. It is an observation output: not simulation state, not hashed, not in checkpoints. It starts at the first tick, closes at kernel shutdown or at the size cap, and is deleted with its run folder. The clock is the simulation tick; no wall-clock value is written.

**A design-fit review (architecture-reviewer, mode design-fit) runs on plan.md before any code**: this adds a durable record and a shared writer. The plan gives the key, the lifecycle and the list of functions called from outside.

## Problem
No saved file says where every body was on every tick. The replay chunks lose ticks and are very large.

## Approach
A second small observer on the hook the cause record already uses, with a shared file writer, changed fields only, and regular full frames.

## Revert Path
Revert the PR. It is off by default, so nothing else depends on it.

## Implementation Notes
Commit 1 (approval point 4, behaviour-preserving): `_Row`/`_RowFile` and the next-free-name helper moved from `src/observability/cause_record.py` to `src/observability/row_file.py` as `RowFile(path_factory, queue_size, log_label, flush_each_drain=False, byte_cap=None)` and `open_next_free(directory, stem)`; `RowFile` adds `bytes_written` and a read-only `stopped` flag the writer thread sets once the bytes pass `byte_cap`. `CauseRecord._death/_killer/_removal` now call `death_fact`/`removal_fact` and the frozen `DeathFact` in `src/observability/tick_facts.py`; the cause record keeps its own bookkeeping (`_dead`, `_unrecorded`, the seen-bodies fallback for a killer gone from the prior state, the counters). `removal_fact` returns a fact for any body gone with no death record, alive or not, because the cause record writes a REMOVED row for both (only `removed_alive` needs alive). Byte equality: the same frontier_marches seed 42 300-tick cell_probe run before and after the change gives cause record files that differ only in the pid inside `run_id`.

Commit 2 (the recorder): `src/observability/review_record.py` — `ReviewSettings`/`load_review_settings` (config/simulation_quality/review_record.yaml, validated like cause_record.yaml) and `ReviewRecord.open_for(run_id, run_dir)` / `observe` / `close(reason)`; module helpers `_tick_row`, `_arrival_marks`, `_death_marks`, `_gone_marks`, `_fight_marks`. `src/observability/review_record_rows.py` (pure): `body_fields`, `goal_of`, `body_facts`, `arrival_how`, `terrain_runs`, `static_world`, `mode_name`, `number`, `point`. The observer builds a tick's rows into locals and commits its own memory only after every row is built, so a raise leaves it as it was (counted in `errors`, one `seq` used, next row a key). A failed push sets the forced key. JSON encoding stays on the writer thread (RowFile encodes in `_write`). Size cap: `RowFile` counts bytes and sets `stopped` on the writer thread; `observe` reads it first and closes with reason `size_cap`; `RowFile.close(discard_queued=True)` counts the rows still queued as `dropped`. `gone` marks only a body alive in prior and with no death mark (removal_fact alone also returns dead bodies). Arrival `how` comes only from `update.entity_spawn_sources`, else `"unknown"`. Wiring: `EventRecorder.for_run` opens it before the recorder is built (closing an opened cause record if it refuses), `observe_causes` calls it, `_close_causes` closes it; `ObservabilityConfig.review_record_enabled()`; `--review-record` on `cli` and `serve` through `_add_review_record_flag`/`_switch_review_record` in src/cli/entry.py (sets `OBS_REVIEW_RECORD=1`); `RunArtifactRepository.resolve_path` key `review_record`. Docs: docs/observability/review_record.md and one line in cause_record.md. Fixture: tests/fixtures/review_record/frontier_living_world_42.jsonl (88 KB; 40 pinned ticks, keys every 20, staged wolf pregnancy). Deviations are listed in plan.md. Criterion 10 (cost measurement) is not done here: the seat lead runs it after this commit.

## Test Summary
Criterion 10 (cost), measured in a quiet window granted by rpg-planner-ubuntu, 2026-12-24 14:24:45-14:40:07Z (evidence: stored_artifacts/<id>/review_record_cost.jsonl; script beside it as .txt):
- simq_scale_stress_seed42 (74 bodies, the largest world; none has 100), seed 42, 1000 ticks, pinned gate kernel, one process per run.
- State hash equal on every tick, record off vs on; final hash equal in all 6 runs.
- Order off, on, off, on: mean 134.95 / 134.23 / 128.30 / 124.98 ms; p95 308.3 / 298.0 / 287.3 / 287.6 ms; loop CPU 135.6 / 135.1 / 129.2 / 126.1 s; load about 1.2.
- The two off runs differ by 5.0%, more than any on-off difference (paired: -0.5% and -2.6%). The added cost is below this host's run-to-run drift; no sign of it near the 2% bar.
- Size: 1.05 MB per 1000 ticks (1,099,886 B, 1305 rows: 990 tick, 11 key, 228 mark, 74 body); dropped 0, errors 0, missing ticks 0.
Result: commit 2 — targeted run (new tests + cause record + row file + tick facts + both real-kernel files + observer architecture test) 115 passed, 0 failed; tests/unit/observability + tests/unit/cli (not slow) 1513 passed, 2 failed, 1 skipped — the 2 are test_simulation_mining_pipeline.py (duckdb, untouched code, the same two as commit 1), 12/12 pass alone; tests/architecture -k "observ or cause or review" 35 passed; observability integration flows that read resolve_path keys 14 passed. codebase.health check OK (no new or worse row from this change; the 2 new/2 worse listed are report-only jscpd rows in untouched files); import contracts 17 kept, 0 broken; ruff clean on the new src modules.
Criteria: 1 test_the_state_hash_of_every_tick_is_the_same_with_the_record_on_and_off[OFF/LIGHT]; 2 test_ticks_the_governor_holds_in_survival_each_have_a_row_and_the_mode_change_shows (+ unit test_a_mode_change_is_written_on_the_tick_it_changes); 3 test_replaying_the_deltas_from_any_key_gives_the_fields_of_every_tick; 4 test_a_hazard_death_a_hunger_death_and_a_kill_each_give_one_mark_with_the_cause_or_the_killer, test_arrivals_carry_their_declared_source_and_an_add_with_none_is_unknown, test_a_risen_arrival_names_its_corpse_and_the_body_it_was, test_a_body_removed_alive_gets_one_gone_mark_and_no_later_rows, real kernel test_a_real_run_records_arrival_death_and_movement_for_two_kinds_one_not_a_person; 5 test_a_full_queue_gives_a_count_a_seq_hole_and_a_full_key_next, test_an_error_while_observing_gives_a_count_a_hole_and_a_full_key_next; 6 test_another_process_reads_whole_lines_up_to_a_recent_tick_while_the_run_goes, test_two_kernels_in_one_process_write_two_files_and_leave_no_thread; 7 test_switched_off_there_is_no_file_and_no_thread (+ unit switch tests); 8 test_cause_record.py unchanged (32 passed) and the commit-1 byte check; 9 tests/architecture/test_cause_record_is_an_observer.py (new modules in OBSERVERS, test_no_module_under_ai_engine_or_systems_imports_a_run_record + control); 10 not run here; 11 test_the_committed_fixture_is_a_whole_record_a_reader_can_play; size cap test_at_the_size_cap_the_footer_says_so_is_the_last_whole_line_and_nothing_follows.
Commit 1: tests/unit/observability (not slow) 1460 passed, 2 failed (same duckdb pair), 1 skipped; tests/architecture -k "observ or cause" 32 passed; test_cause_record.py unchanged, 32 passed; test_row_file.py + test_tick_facts_death.py 21 passed.

## Files Changed
- src/observability/row_file.py (new in commit 1; commit 2: `close(discard_queued)`)
- src/observability/tick_facts.py
- src/observability/cause_record.py
- src/observability/review_record.py (new)
- src/observability/review_record_rows.py (new)
- src/observability/event_recorder.py
- src/observability/config.py
- src/observability/reporting/artifact_repository.py
- src/cli/entry.py
- config/simulation_quality/review_record.yaml (new)
- docs/observability/review_record.md (new)
- docs/observability/cause_record.md
- tests/unit/observability/test_row_file.py (new)
- tests/unit/observability/test_tick_facts_death.py (new)
- tests/unit/observability/test_review_record.py (new)
- tests/integration/observability/test_the_review_record_through_the_real_kernel.py (new)
- tests/architecture/test_cause_record_is_an_observer.py
- tests/fixtures/review_record/frontier_living_world_42.jsonl (new)
- agent-working/stored_artifacts/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE/plan.md (revisions, approval, Deviations)
- agent-working/stored_artifacts/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE/investigation.md (this run's investigation)
- agent-working/tickets/inprogress/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE.md
- agent-working/agent-monitoring/data/2026-W52/ (monitoring shard)

## Completion Summary
An opt-in review record (`OBS_REVIEW_RECORD` or `--review-record`) writes `data/runs/<run_id>/review_record.jsonl` from the cause record's per-tick hook in every governor and observability mode: a header with the static world, a body row per body, full keys every 100 ticks and after any loss, a changed-fields row every tick, typed arrival/death/gone/fight marks, and a footer with counts and the close reason (shutdown or size_cap). It shares the cause record's writer and death logic (commit 1), writes no state and is read by nothing in the simulation. Criterion 10: no cost found; the on-off difference is smaller than the host's own drift of about 5%, so a cost under that would not show; 1.05 MB per 1,000 ticks on a 74-body world (Test Summary).
