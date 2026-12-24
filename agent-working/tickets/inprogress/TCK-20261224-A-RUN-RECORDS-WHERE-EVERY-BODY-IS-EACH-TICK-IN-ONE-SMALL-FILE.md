---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE
phase: open
date: 2026-12-24
tags: [observability, reporting]
---

# TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

## Title
A run writes where every body is, each tick, to one small file (the review record)

## Status
INPROGRESS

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

## Test Summary
Result: commit 1 — tests/unit/observability (not slow) 1460 passed, 2 failed, 1 skipped; the 2 failures are test_simulation_mining_pipeline.py duckdb OutOfMemory on this host, untouched code, 12/12 pass alone. tests/architecture -k "observ or cause" 32 passed. test_cause_record.py unchanged, 32 passed; new test_row_file.py + test_tick_facts_death.py 21 passed.

## Files Changed
- src/observability/row_file.py (new)
- src/observability/tick_facts.py
- src/observability/cause_record.py
- tests/unit/observability/test_row_file.py (new)
- tests/unit/observability/test_tick_facts_death.py (new)
- agent-working/stored_artifacts/TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE/plan.md (Deviations)

## Completion Summary
