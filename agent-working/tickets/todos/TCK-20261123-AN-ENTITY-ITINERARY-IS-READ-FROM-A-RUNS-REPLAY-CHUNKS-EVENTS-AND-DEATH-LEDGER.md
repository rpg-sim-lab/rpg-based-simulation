---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER
phase: open
date: 2026-11-23
tags: []
---

# TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER

## Title
An entity's itinerary (its key moments) and its full route (every tick) are read from a finished run's replay chunks, events and death ledger

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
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
1. A read-only reader, `src/observability/reporting/entity_itinerary.py`. It makes one pass over a run dir's replay chunks, simulation events and death ledger for one entity id.
2. Default output, the itinerary: key moments only, with building names and kinds from a 0-tick compile. Example: "t310 heads to Work Hall#20003 (12,4) → t360 arrives → … → t1200 dies (STARVATION)". The moments are:
   - a target change;
   - an arrival on a building's service tiles;
   - a lodging change;
   - a movement-mode change (flee, hold);
   - a gold change;
   - combat start and end (from simulation_events);
   - death (death ledger).
3. `--full`, the route: every tick's (tick, x, y, target, mode, lodged_in), written as JSONL or CSV.
4. Gap check: the reader checks that the chunk ticks are continuous and prints every gap (a dropped buffer, or replay turned off). It never fills in a missing tick.
5. CLI: the `inspect` stub in src/cli/entry.py becomes `inspect --run <dir> --entity <id> [--full] [--format jsonl|csv]`. The stub's old --id/--seed/--ticks flags and its print line go.
6. The output is a shaped read model (typed records), not raw domain objects.
7. Target naming (a finding by agent-working-designer via the leads; lead-planner-u24 verified updates.py:64 `target_set: Optional[tuple[float, float]]`). Targets are COORDINATES, not building ids.
   - "heads to <building>" comes from matching the target tile against the compiled buildings' tiles or service tiles (service_reach.py:22: the building tile plus its 4 neighbours).
   - The strategic objective's target (a building id string), if present in the update, is a second source.
   - A target that matches no building is reported as a bare position.

## Out of Scope
- Any change to what a run records (event richness, replay policy, the kernel).
- Running a simulation. The 0-tick compile is not a run.
- Drawing the route (a later consumer of the --full output).

## Acceptance Criteria
1. On a small fixture run, the itinerary lists the expected moments in tick order, with building names.
2. `--full` emits one row per recorded tick, and its fields match the chunk updates.
3. A fixture chunk with a deliberate tick gap makes the reader report that gap. The rows on either side are intact and nothing is invented.
4. A missing death-ledger or events file degrades with a stated note; it never crashes.
5. An architecture test shows that reading does not change the run dir.
6. The docs are updated: an observability doc names the tool, its inputs and its gap rule.
7. A target on a building's service tile is named with that building; a target on no building prints as a bare (x, y).
8. A run whose chunks lack a field (for example lodged_in_*) reports that field as UNKNOWN and lists the missing fields; it never reads a missing key as "not lodged".

## Related Tickets
- TCK-20261020-INSPECT-PANEL-READS-A-STATE-SELECTED-SHAPE-THE-BACKEND-DOES-NOT-SERVE (a different "inspect", the frontend panel; checked, not a duplicate)

## Related Docs
- docs/observability/ (the home of the tool's doc); docs/engine/kernel.md (the persistence phase)

## Related Stored Artifacts
- #715 7094402354, 7095232561, 7095238616

## Related Code Areas
- src/observability/reporting/ (history_query.py, run_report.py, run_determinism.py); src/cli/entry.py; src/core/updates.py; src/engine/kernel.py; src/worldbuilding/compiler.py; the replay manager

## Assumptions / Open Questions
- Sample run dirs come from lead-planner-u24 on request. The test fixture is built small and committed under tests/, not copied from data/runs.
- The --full output path is a CLI argument and defaults to stdout. Nothing is written into the run dir.
- Order: the rpg backlog, behind #995 and #996. It needs no host slot for a run, but its tests need a host gap.

## Durable state, lifecycle and clocks
None. The tool is read-only, and its output is ephemeral.

## Implementation Notes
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
- A chunk is a list of REFINED_UPDATE events. payload.update.entity_updates is keyed by the entity id as a STRING.
- navigation.target_set is [x, y]. updates.py:64 types it Optional[tuple[float, float]] (verified by lead-planner-u24).
- Older chunks have no lodged_in_* keys at all. A missing key means UNKNOWN, never "not lodged", so the tool prints which fields a run's chunks lack.

## Test Summary

## Files Changed

## Completion Summary
