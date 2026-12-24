---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS
phase: open
date: 2026-12-24
tags: [observability, engine]
---

# TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS

## Title
Replay chunks skip every tick the governor spends in SURVIVAL, and the manifest reports no loss

## Status
INPROGRESS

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
None.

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
`ReplayManager.on_tick_end` runs on every tick, also in SURVIVAL. Let it note a tick for which nothing was recorded and extend the current missing range; `finalize` writes the ranges. This covers every cause, not only SURVIVAL.

## Revert Path
Revert the PR. The manifest fields are additions; chunk files do not change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
