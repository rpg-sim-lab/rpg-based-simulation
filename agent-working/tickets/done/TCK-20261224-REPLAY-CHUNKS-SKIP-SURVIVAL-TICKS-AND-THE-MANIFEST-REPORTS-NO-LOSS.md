---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS
phase: done
date: 2026-12-24
tags: [observability, engine]
---

# TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS

## Title
Replay chunks skip every tick the governor spends in SURVIVAL, and the manifest reports no loss

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 5; src S; layers 1

## Request Summary
A run's replay chunks can lack hundreds of ticks while its `manifest.json` says `dropped_events: 0`. A reader cannot tell a tick with no record from a complete stream.

Traced read-only on four runs by rpg-implementer-ubuntu-2 on 2026-12-24 (rpg-planner-ubuntu read the code path, not the runs):

| run | ticks with a REFINED_UPDATE row | SURVIVAL periods that equal a gap |
|---|---|---|
| run_1798105464_5169_1821804_29e149ce | 303 of 500 | 3 of 3 |
| run_1798100407_5169_1704850_f2606968 | 3,663 of 3,826 | 14 of 14 |
| run_1798104165_5169_1781492_7da94d87 | 3,731 of 5,000 | 53 of 53 |
| frontier_marches_42_200_1244567_dcde8b97 | 136 of 200 | 3 of 3 |

No gap and no SURVIVAL period is left over.

## Scope
- The replay manifest names the ticks that have no replay event, as tick ranges, and their total.
- The manifest also counts the other silent losses: events evicted under `EVICT_OLDEST`, chunks whose write failed, and a final rotation that was skipped.
- The last chunk's manifest entry gets its real `end_tick`. Today `finalize` passes the chunk's start tick.
- Decide and state in the replay contract which tick label a chunk's range uses. Today it is one off from the `REFINED_UPDATE` ticks.

## Out of Scope
- Capturing replay in SURVIVAL. Turning capture off under pressure is the replay contract's law ("Sink Pressure and Quota").
- Governor thresholds, dwell time and tick budgets.
- Speeding up chunk writing. Each chunk is serialised twice (once to write it, once for the size average); this is a flag only, under the owner's hold on engine optimisation (#715 7277753834).
- The run review tool's recorder.

## Acceptance Criteria
- A run forced into SURVIVAL for a known span has a manifest whose missing range equals that span, and a run without SURVIVAL reports none. The first test fails before the change.
- `no_replay` runs still write no events, and their manifest does not claim a complete stream.
- An evicted event and a failed chunk write each raise their own count in a test.
- The last chunk's `end_tick` is its last tick.
- Chunk files are byte-equal before and after the change for one world, seed and `PYTHONHASHSEED`; the state hash is unchanged.
- Existing readers of `metrics.dropped_events` still work.

## Related Tickets
- TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER: where the gaps were found; the full trace is in its Implementation Notes.
- TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER: same files; land after it.

## Related Docs
- docs/engine/contracts/replay_contract.md
- docs/engine/matrices/replay_mode_matrix.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
- src/engine/replay_manager.py
- src/engine/replay_buffer.py
- src/engine/replay_sink.py
- src/engine/kernel.py
- src/engine/policy.py

## Assumptions / Open Questions
- SURVIVAL depends on wall-clock tick cost, so which ticks are missing differs between two runs of one seed. The contract's claim that two runs write byte-equal chunks holds only when neither run enters SURVIVAL.
- Inferred, not measured: many gaps start just after a chunk rotation (3 of 3, 7 of 14, 21 of 53), so writing a chunk may itself push the next tick over budget.

## Durable state, lifecycle and clocks
Run metadata in the replay manifest only, written at finalize. No simulation state and no wall-clock value is added.

## Problem
`GovernorPolicy.from_mode(SURVIVAL)` sets `replay_allowed=False`. The kernel then skips both emits, and `ReplayManager.emit` would return early too. The manifest's `dropped_events` is only the buffer's truncation counter, so none of this is reported.

## Approach
`ReplayManager.on_tick_end` runs on every tick, also in SURVIVAL. It notes a tick whose `REFINED_UPDATE` was not kept and extends the current missing range; `finalize` writes the ranges (`ticks_without_replay`), the chunks that were not written (`unwritten_chunks`, with ticks and cause) and `metrics.evicted_events`. This covers every cause, not only SURVIVAL. Manifest ticks become the tick that ran; the rotation points do not move.

## Revert Path
Revert the PR. The new manifest fields are additions. Chunk `start_tick`/`end_tick` change meaning in new manifests (now the tick that ran), so ranges in run folders written before and after differ by the label; chunk files do not change.

## Implementation Notes
- Design read by rpg-planner-ubuntu on plan 2189fb2ad: OK after five changes, all taken (plan.md, "Design read"): real ranges 100 then 101 ticks per chunk with the rotation points kept; the TICK_END note; recorded means the REFINED_UPDATE was kept; one `unwritten_chunks` list; a complete-stream rule.
- Manifest ticks are now the tick that ran. The rotation state keeps its post-advance label, so the rotation points and the chunk files are unchanged; only the manifest ranges move (no code reads them).
- `persist_chunk` catches its own write errors and returns False, so `write_failed` is recorded from that return; a manifest write failure after a written chunk is not listed.
- Flag only (#715 7277753834): each chunk is still serialised twice, once to write it and once for the size average.
- Not in this PR (rpg-planner-ubuntu raises it with testing-planner): the cognition gate's `replay_problem` reads only `dropped_events`.

## Test Summary
- New tests/unit/engine/test_replay_manifest_reports_lost_ticks.py: 20 tests, all 20 fail on the old code. Manager level (gaps, a gap over a rotation, a gap open at finalize, a filtered or truncated update, eviction, a refused and a real failed write, a manifest write failure, a skipped final rotation, ranges over four chunks against the REFINED_UPDATE ticks in the files, a run starting at tick 1) and real kernel (SURVIVAL forced for ticks 10..19, control without it, `no_replay`).
- Existing replay tests pass: test_replay_chunk_rotation, test_replay_pressure, test_non_blocking_io, test_replay_digest_cadence, test_replay_chunks_are_reproducible, test_replay_chunks_are_equal_across_hash_seeds.
- Evidence, frontier_living_world, seed 42, 250 ticks, PYTHONHASHSEED=0, pinned kernel, main 3e984abd1 as control: the 3 chunk files' sha256 and the final state hash (31823a101cce383c) are equal on main and the branch. With SURVIVAL forced for ticks 120..149, both runs hold 220 REFINED_UPDATE ticks; main's manifest says COMPLETED, dropped_events 0 and nothing else; the branch's lists ticks_without_replay [[120, 149]], total 30.
- ruff rule counts and mypy errors on both src files are unchanged against main; complexipy passes (highest `_execute_persistence` 10).

## Files Changed
- src/engine/replay_manager.py, src/engine/replay_buffer.py
- tests/unit/engine/test_replay_manifest_reports_lost_ticks.py (new)
- docs/engine/contracts/replay_contract.md (label rule, loss fields, complete stream, Limit line rewritten)
- agent-working/stored_artifacts/TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS/

## Completion Summary
The replay manifest now names the ticks with no kept REFINED_UPDATE (`ticks_without_replay`), lists unwritten chunks with their ticks and cause, counts evicted events, labels every tick as the tick that ran, and ends the last chunk at its last tick. Chunk bytes and the state hash are unchanged. Capture in SURVIVAL stays off.

