---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER
phase: open
date: 2026-12-22
tags: [determinism, observability]
---

# TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER

## Title
Replay chunks write string sets in hash order, so one world and seed gives different chunk bytes at different PYTHONHASHSEED values

## Status
OPEN (filed by rpg-implementer-ubuntu-3 on rpg-planner-ubuntu's decision; not dispatched)

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 5; src small; layers 1

## Request Summary
Found while working on TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE. A replay chunk writes a Python set in iteration order. For strings that order follows PYTHONHASHSEED, so two runs of one world and seed at different hash seeds can write different bytes. No current guarantee is broken: `docs/engine/deterministic_execution.md` leaves "any PYTHONHASHSEED" unclaimed (tier DET-PORT-1), and the gate harness pins the hash seed to 0, so its cells cannot show this.

Evidence (frontier_living_world, seed 42, 200 ticks, no entity added, main c0d9f5d3f): hash seeds 0 and 1 gave equal chunks (chunk_0001 sha256 47ae33e2d1a2858e...); hash seed 7 gave a different chunk_0001 (824f12c06272da38...) of the same size.

| Field | Status |
|---|---|
| `dirty_set.region_ids` | SEEN to differ, order only: ['goblin_camp', 'hometown'] against ['hometown', 'goblin_camp']; the only difference in those runs |
| `dirty_set.camp_ids` | a string set seen in the replay; order difference read from the code, not seen |
| `entities_add[].identity.traits` | a string set seen in the replay; order difference read from the code, not seen |
| `processed_transaction_ids` | read only: built by `list(set)` in `StateUpdate.merge_many` (src/core/updates.py) and in src/engine/economy.py:278; not seen to differ |

## Scope
- Proposed fix: `ReplaySink._clean_for_json` writes a set or frozenset in a sorted, type-stable order, and `StateUpdate.replay_form` sorts `processed_transaction_ids`.
- A test that runs one world and seed in two processes at hash seeds 0 and 7 and compares the raw chunks; it fails on the current code.
- Remove the "at one PYTHONHASHSEED" limit from the documents and from parity entry INFRA-444.

## Out of Scope
- The order of sets inside the simulation itself, unless the open question below shows it reaches a digest.
- Other DET-PORT-1 claims (executor backends, worker counts).

## Acceptance Criteria
1. Two processes at hash seeds 0 and 7 write byte-equal chunks for one world and seed, with and without an added entity; the test fails before the fix.
2. The final state hash and every TICK_END hash are unchanged.
3. The open question is answered in the ticket.

## Related Tickets
- TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE
- TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE

## Related Docs
- docs/engine/deterministic_execution.md
- docs/engine/contracts/replay_contract.md

## Related Stored Artifacts

## Related Code Areas
- src/engine/replay_sink.py (_clean_for_json)
- src/core/updates.py (merge_many, replay_form)
- src/engine/economy.py
- src/engine/apply.py:362-363

## Assumptions / Open Questions
- OPEN: does the order of `processed_transaction_ids` reach the live state or a digest? src/engine/apply.py:362-363 extends the state's list with the update's list in that order. Not investigated.
- The fix changes chunk bytes once against older runs (integer sets are reordered too), so a raw chunk comparison across the fix commit will differ. Land it when no lane is comparing chunks.

## Durable state, lifecycle and clocks
Adds no durable state; changes only the written replay copy.

## Problem
Replay bytes depend on the interpreter's hash seed.

## Approach
Sort at the point of writing; see Scope.

## Revert Path
Revert the commit; only replay bytes change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
