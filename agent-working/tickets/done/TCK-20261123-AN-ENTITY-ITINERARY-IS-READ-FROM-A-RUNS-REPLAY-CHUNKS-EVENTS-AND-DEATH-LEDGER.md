---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER
phase: done
date: 2026-11-23
tags: []
---

# TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER

## Title
An entity's itinerary (its key moments) and its full route (every tick) are read from a run's review record

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Amended 2026-12-24 (#1093 8028699356). The source is now the run's review record (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE), not the replay chunks. Two facts changed: replay chunks lose every tick the governor spends in SURVIVAL, and "No reader exists" is no longer true: `tools/rpg_measure/three_view_review.py` and `replay_reader.py` read chunks since TCK-20261207. The chunk reader planned here is dropped. The 0-tick compile is dropped too: the file's header holds the buildings.

The text below is the original request and survey.

OWNER DIRECTION, #715 7094402354. The owner's words: "A tool that reads the replay files, looking good, but if you can build a route tracking (every moment) it would be good, you can decide between the complex and simple information, either easy to implement".

Routing: re-routed to rpg-planner as RPG observability (#715 7095232561; the ubuntu routing was withdrawn in 7095238616). rpg-designer confirms the shape (relayed by lead-planner-u24).

The lead's survey at dc379344b, as the lead labelled it ([code] = read in the code, [inf] = inference):
- The default LIGHT event files have no arrival, work, eat, rest, flee, lodging or project events [code].
- The replay chunk_*.json files are on by default (kernel.py:644-655, 365-378) [code].
  - They hold each tick's per-entity update: new_position, target_set, path_set, lodged_in_set, movement_mode_set and property_updates (core/updates.py:77-94, 200) [code].
  - No reader exists [code].
- Building ids are 20000+ in spec order (worldbuilding/compiler.py:660-686) [code]. Their names and positions need a 0-tick compile from the manifest's seed and world [code + inf].
- The replay buffer can drop its oldest entries (replay_manager.py:48-53), and the governor can turn replay off (kernel.py:220, 552) [code].

rpg-planner inspected at cdb0d4f09:
- `src/cli/entry.py:46-49`: the `inspect` subparser takes --id/--seed/--ticks.
- `src/cli/entry.py:939-940`: the handler only prints "V2 Inspect mode not yet fully implemented...".
- No test under tests/ references this stub; the `inspect` hits in tests/cli are the world and lab CLIs.

## Scope
1. A read-only reader, `tools/rpg_measure/review_record_reader.py`, standard library only, like `cause_record_reader.py`. It imports nothing from `src`, so using it needs no host slot for a simulation run.
2. `itinerary FILE --entity ID [--from T] [--to T]`: key moments in tick order, one short line each. The moments: birth, target change, arrival, lodging change, mode change, goal change, gold change, start and end of a fight, death with its cause. Example: "t310 heads to work_hall#20003 (12,4)", "t360 arrives", "t1200 dies (starvation)".
3. `route FILE --entity ID [--format jsonl|csv]`: one row per recorded tick: tick, x, y, target, mode, lodged_in, goal, action, gold, hp.
4. `world FILE [--every N]`: a few lines per period for an agent: living, births, deaths by cause, fights.
5. Targets are coordinates. One on a building's tile or on one of its 4 neighbours is named with that building; any other prints as (x, y).
6. Gaps: missing ticks print as "ticks A to B missing". Nothing is filled in, and no arrival or fight is read across a gap. The exit code says the record was not whole.
7. An unclosed file is read and labelled. An unknown field prints as UNKNOWN.

## Out of Scope
- Replay chunks, `simulation_events.jsonl` and the death ledger as sources.
- `three_view_review`, which stays for old runs that have only chunks.
- The `inspect` stub in src/cli/entry.py: leave it, or remove it in its own small change.
- Drawing and stills (the review page ticket).
- Judging behaviour, and why a goal was chosen (the decision traces hold that).

## Acceptance Criteria
1. On the committed fixture from a real run, the itinerary lists the expected moments in order, with building names.
2. `route` gives one row per recorded tick, equal to the file's state at that tick.
3. A fixture with a hole prints the gap, and invents nothing across it.
4. An unclosed file, a size-capped file and a wrong schema version each give a clear message.
5. An itinerary of a 5,000-tick run is short enough for an agent: the PR body gives the line count for one busy body, and repeated moments are folded into one line.
6. The reader changes no file, and the README in tools/rpg_measure names it.

## Related Tickets
- TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE (a different "inspect", the frontend panel; checked, not a duplicate)

- TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE (**blocks this**)
- TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY (side by side)
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY

## Related Docs
- docs/observability/ (the home of the tool's doc); docs/engine/kernel.md (the persistence phase)

## Related Stored Artifacts
- #715 7094402354, 7095232561, 7095238616

## Related Code Areas
- src/observability/reporting/ (history_query.py, run_report.py, run_determinism.py); src/cli/entry.py; src/core/updates.py; src/engine/kernel.py; src/worldbuilding/compiler.py; the replay manager

## Assumptions / Open Questions
- Sample run dirs come from lead-planner-u24 on request. The test fixture is built small and committed under tests/, not copied from data/runs.
- The --full output path is a CLI argument and defaults to stdout. Nothing is written into the run dir.
- Seat: rpg-implementer-ubuntu-2, planned with rpg-planner-ubuntu, after the recorder.

## Durable state, lifecycle and clocks
None. The tool is read-only, and its output is ephemeral.

## Problem
Replay chunks lose ticks, and following one body through a run means reading raw files.

## Approach
A small standard-library reader over the review record.

## Revert Path
Revert the PR; nothing else reads it.

## Implementation Notes
- 2026-12-25: reader written over the review record. Arrival and fight ends are derived (rules in tools/rpg_measure/README.md). `level` (added by #1359) is shown when present and prints UNKNOWN for older records.
- 2026-12-25: deleted my pytest basetemp /data/vboxuser/item-census/bt417304 (2.3 GiB, a stopped tests/tools run; S11, asked by lead-planner).
- 2026-12-24, rpg-planner-ubuntu (rpg-planner's decision): this ticket waits. It becomes the text timeline over the run review tool's recorder file (owner #1093 8028699356), and its chunk reader is dropped. No reader code was written.
- 2026-12-24, read-only trace of missing replay ticks (rpg-implementer-ubuntu-2): replay chunks skip every tick the governor spends in SURVIVAL, and nothing counts it.
  - Coverage, counted as distinct ticks with a KERNEL/REFINED_UPDATE row over every chunk in each manifest (TICK_END gives the same gaps shifted by +1):
    - run_1798105464_5169_1821804_29e149ce (rpg-ubuntu): 303 of 500; gaps 101-112, 202-359, 404-430.
    - run_1798100407_5169_1704850_f2606968 (rpg-ubuntu-2): 3,663 of 3,826; 14 gaps, twelve of 11 ticks (404-414, 507-517, 1618-1628).
    - run_1798104165_5169_1781492_7da94d87 (rpg-ubuntu-3): 3,731 of 5,000; 53 gaps.
    - frontier_marches_42_200_1244567_dcde8b97 (rpg-ubuntu-2): 136 of 200; gaps 51-61, 93-127, 159-176.
  - Match: every SURVIVAL period in the run's GovernorModeChanged events, from entry to the tick before exit, equals one gap (3/3, 14/14, 53/53, 3/3), with no gap and no SURVIVAL period left over. The +1 is the event's tick label (governor_transition_event(status, prior_state.tick, tick)).
  - Mechanism:
    - GovernorPolicy.from_mode(SURVIVAL) sets replay_allowed=False (src/engine/policy.py);
    - the kernel skips emit, and ReplayManager.emit returns early (src/engine/replay_manager.py);
    - SURVIVAL starts when one tick's cost is at least 1.5x max_tick_budget_ms, at once (ResourceGovernor._get_indicated_mode).
  - Gap length: recovery needs dwell_time_ticks (default 10), then goes one level up to DEGRADED, which keeps KERNEL rows, so the shortest gap is 11 ticks. Long gaps (202-359) are the same cause held longer: the rolling average stayed above the recovery threshold (sustained overload).
  - Chunk boundaries (inferred, not measured, since per-tick compute times are not saved): many gaps start just after a chunk rotation (3/3, 7/14, 21/53). The background persistence serialises a 4-7 MB chunk twice in pure Python (persist_chunk, then again for its size average), which likely slows the next tick past the budget. Gaps away from boundaries have other spikes, not identified (host stalls possible).
  - Why the manifest shows 0: metrics.dropped_events is ReplayBuffer's drop counter, which only record() raises, and only under TRUNCATE_NEWEST. The governor skip, the kernel skip, EVICT_OLDEST eviction, a failed persist_chunk and a skipped final rotation never raise it.
  - Ruled out:
    - buffer eviction (capacity about 65k items, the largest chunk 202 events);
    - backpressure flush skips (rotation only warns);
    - finalize skips (every manifest COMPLETED, last chunk present).
  - Side findings:
    - the last chunk's manifest entry has end_tick == start_tick (finalize passes _chunk_start_tick);
    - manifest tick ranges are one off against REFINED_UPDATE ticks.
  - No fix here; rpg-planner-ubuntu files the ticket.
Chunk-shape leads, to CONFIRM at investigation. They are from agent-working-designer's local check, relayed by the leads, and NOT verified by either lead:

## Test Summary
- Result: reader tests and tests/tools on the final head: 9395 passed, 2 failed under parallel load (both named below or in the PR notes). On a 5,000-tick run the reader loads in 0.25 s; the busiest body's itinerary (orc#41, 182 fight marks) is 422 lines.
- Known gap: tests/tools/test_delivery_cost_measurement.py::test_bash_command_mix_own_tests_unaffected fails locally: its nested pytest run hits its time limit, alone too, as it did on the #1357 branch without these files.
- Known gap: both readers load the whole file; a record near the 200 MB cap is too big (a 209 MB synthetic one took 13 s and 2.3 GB of heap to parse under node). Limit written in docs/observability/review_record.md.

## Files Changed
- tools/rpg_measure/review_record_reader.py, tools/rpg_measure/README.md
- tests/tools/test_review_record_reader.py, tests/fixtures/review_record/

## Completion Summary
A read-only reader prints one body's key moments, its tick-by-tick route and a few lines per period about the world, from a run's review record. Missing ticks are printed as missing.
