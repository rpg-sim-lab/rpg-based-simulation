---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE
phase: open
date: 2026-11-29
tags: [determinism, observability]
---

# TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE

## Title
The replay of a run that adds an entity is not byte-reproducible: the added entity's live timeline (random event id, wall-clock times) is written into the chunk

## Status
OPEN (filed by rpg-planner-ubuntu; not dispatched)

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
Found by the gate cell of TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE (#715 GO 7256536379; crowded_frontier seed 46, 5000 ticks, 8bf2d56e6 against 4c571d2e6; result STOP; seal /home/vboxuser/hc-gate/out/SHA256SUMS sha256 570c57ddfbdea044ae3a23bbf97b565ae5c00be7ce0de46d9558abe20d72deea). One replay event differs: chunk_0041 event 60, REFINED_UPDATE at tick 4170, only `payload.update.entities_add[0].timeline`. It is the text of a deque with one `demographic_birth` SimulationEvent; `event_id`, `timestamp` and `created_at` differ, everything else is equal. Gate metrics and the final hash are equal (timeline is not in the canonical state).

Read in the code (the cause is read, not yet shown by a run of one version against itself):
- `StateUpdate.replay_form` (src/core/updates.py, #1014) strips wall-clock counters but keeps `entities_add` entities whole, and `EntityState.timeline` is a plain field.
- The event takes a uuid4 `event_id` and wall-clock `timestamp`/`created_at` by default (src/observability/events.py).
- The kernel appends to the live `entity.timeline` after the update is emitted (the event says tick 4171 inside the tick 4170 update), and the chunk is written later on a background thread. So the chunk holds whatever the live deque contains at write time.

So the claim of TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE (#1014: two runs of one world and seed write byte-equal chunks) holds only while no entity is added. Its test runs 12 ticks with no birth. TCK-20261031-SIMULATION-EVENT-ID-IS-A-RANDOM-UUID-SO-NO-EVENT-STREAM-IS-REPRODUCIBLE covers the random id in event streams, not this path into replay.

Reading by rpg-planner (u24), relayed by lead-planner 2026-11-29, inspected on origin/main and not executed (this is the single ticket for this cause; no separate rpg ticket):
- `EntityState.timeline` is non-canonical (state.py:915/:981, compare=False, maxlen 200). Nothing in checkpoint, persistence or replay reads it, and no decision does; `cooperation/phase.py:110/:158` gates its own appends by its length. Replay and read-model only: not an M1 determinism HARD.
- The uuid4 and time.time defaults are on SimulationEvent (src/observability/events.py:56/:64/:77) since 28bd6e137 (#9). #1019 only exposed it: newborns are the only mid-run `entities_add` carrying a live timeline.
- Race: plausible. apply.py:790-794 hands the same deque to each new entity state and the kernel appends after commit. Not shown.

## Scope
- Keep the live timeline out of the replay: the copy handed to the emit must not hold an added entity's `timeline` (or must hold a fixed, empty one). Prefer `replay_form`, which already owns this rule.
- Search the replayed update for any other field that is a live mutable observability object or carries a wall-clock or random value, and list the result.
- Check whether a background chunk write can iterate the deque while the kernel appends to it (a "mutated during iteration" error would be logged and the chunk lost), and state the answer.
- A test: two runs of one world and seed that include an added entity write raw byte-equal chunks; it fails on the current code.
- Correct every statement that says chunks are reproducible without that limit (the test's docstring, docs/engine/contracts/replay_contract.md or deterministic_execution.md, the parity entry), or restore it as true.

## Out of Scope
- Deterministic ids and times across all event constructors (an observability decision; suggested post-M1 by rpg-planner, not an owner decision).
- The event id itself and the event stream files (TCK-20261031-SIMULATION-EVENT-ID-IS-A-RANDOM-UUID-SO-NO-EVENT-STREAM-IS-REPRODUCIBLE).
- The replay hash cadence change, which does not touch this path.
- Births or other simulation rules.

## Acceptance Criteria
1. Two same-seed runs with at least one added entity write byte-equal chunks, unmasked; the test fails on the code before the fix.
2. The final state hash and gate metrics do not change.
3. The search result and the background-write answer are recorded in the ticket.
4. Readers of the replayed entity's `timeline` are found, or listed as none.
5. The documents and the parity entry match the code.

## Related Tickets
- TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE
- TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE
- TCK-20261031-SIMULATION-EVENT-ID-IS-A-RANDOM-UUID-SO-NO-EVENT-STREAM-IS-REPRODUCIBLE

## Related Docs
- docs/engine/contracts/replay_contract.md
- docs/engine/deterministic_execution.md

## Related Stored Artifacts

## Related Code Areas
- src/core/updates.py (StateUpdate.replay_form)
- src/core/state.py (EntityState.timeline)
- src/engine/kernel.py, src/engine/replay_manager.py, src/engine/replay_sink.py
- src/observability/events.py, src/observability/entity_timeline.py
- tests/unit/engine/test_replay_chunks_are_reproducible.py

## Assumptions / Open Questions
- A control run of the base version against its own sealed run is being prepared (lead-planner, 2026-11-29); if it does not differ in exactly this field, the cause above is wrong and this ticket must be re-read.
- Whether the live timeline in the replay has any intended reader is not known.

## Durable state, lifecycle and clocks
Adds no durable state. `EntityState.timeline` is in-memory, non-canonical, bounded at 200 entries; the fix changes only the replay copy.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
