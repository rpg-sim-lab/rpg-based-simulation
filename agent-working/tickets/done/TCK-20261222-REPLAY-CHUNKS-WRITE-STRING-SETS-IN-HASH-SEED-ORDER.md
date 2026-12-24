---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER
phase: done
date: 2026-12-22
tags: [determinism, observability]
---

# TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER

## Title
Replay chunks write string sets in hash order, so one world and seed gives different chunk bytes at different PYTHONHASHSEED values

## Status
DONE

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
- Fix: `ReplaySink._clean_for_json` writes a set or frozenset in a sorted, type-stable order.
- Changed scope (2026-12-24, agreed with rpg-planner-ubuntu): `StateUpdate.replay_form` does NOT sort `processed_transaction_ids`. #1241 already made that list first-seen ordered, and sorting only the replay copy would make it disagree with the order that apply commits (see the answered question below).
- A test that runs one world and seed in two processes at hash seeds 0 and 7 and compares the raw chunks; it fails on the current code.
- Remove the "at one PYTHONHASHSEED" limit from the documents. Parity entry INFRA-444 is left alone, per the dispatch (the ledger is updated per milestone, #1093 8024911069); the PR body names it.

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
- ANSWERED (2026-12-24, codebase-implementer): yes, it did reach durable state, and that is already fixed on main by #1241 (TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES, SUB-405, intentional divergence 2.283). Evidence: `apply.py` extends `WorldState.processed_transaction_ids` (a durable list, src/core/state.py) with the update's list in its order. Divergence 2.283 measured, on the old code, one of six `urban_political` seed-42 runs ending 2 of 43,230 leaves apart: two wage ids swapped. On main, `StateUpdate.merge_many` (src/core/updates.py) and `ResourceTransactionSystem.resolve_all` (src/engine/economy.py) now build the list in first-seen order with `dict.fromkeys` and dict union, with no set of strings, so the order no longer follows PYTHONHASHSEED. No new defect, so no stop. Consequence for scope: `replay_form` does not sort `processed_transaction_ids`. The list is already deterministic, and sorting only the replay copy would make it disagree with the order that apply commits.
- The fix changes chunk bytes once against older runs (integer sets are reordered too), so a raw chunk comparison across the fix commit will differ. Land it when no lane is comparing chunks.

## Durable state, lifecycle and clocks
Adds no durable state; changes only the written replay copy.

## Problem
Replay bytes depend on the interpreter's hash seed: `ReplaySink._clean_for_json` (src/engine/replay_sink.py:51 on main) wrote a set in iteration order, which for strings follows PYTHONHASHSEED.

## Approach
`ReplaySink._clean_for_json` writes a set or frozenset as a sorted list: numbers by value first, then other members (NaN included) by their compact JSON text. Nothing in the simulation is sorted; `replay_form` and `processed_transaction_ids` are unchanged.

## Revert Path
Revert the commit; only replay bytes change.

## Implementation Notes
- `_set_member_sort_key`: numbers by value first, then every other cleaned member by its compact `json.dumps(sort_keys=True)` text. The order is total and stable across processes, and sorting never compares a str with an int. Lists and tuples keep their order.
- Integer sets are reordered too, so chunk bytes change once against older runs. A raw chunk comparison across this commit will differ.
- On main 9fabe2a8c, a 200-tick run with no added entity writes no string set with two or more members (the ticket's `dirty_set.region_ids` difference was seen at c0d9f5d3f). So the no-entity test is a guard. Only the added-entity test (newborn `identity.traits`) was red before the fix.
- Control tree for the evidence run: `/data/vboxuser/tmp/replay-hashseed-control` (git archive of origin/main 9fabe2a8c). Left for the planner's cleanup decision.

## Test Summary
- Red before the fix (main's `replay_sink.py`): `test_two_hash_seeds_write_byte_equal_chunks_when_an_entity_is_added` failed on `chunk_0000.json`, and `test_a_string_set_is_written_in_sorted_order` failed.
- Green after the fix: the new file passes (5 tests), and `tests/unit/engine` plus the three core tests that use the sink pass (2364 passed, 3 skipped, slow tests included).
- Evidence (AC 2): frontier_living_world, seed 42, 200 ticks, `replay_digest_every_tick` on, PYTHONHASHSEED 0. Branch against an archived origin/main 9fabe2a8c: final hash equal (2ce0b86ac8208f6e...), all 200 TICK_END hashes computed and equal.

## Files Changed
- src/engine/replay_sink.py
- src/core/updates.py (docstring only)
- tests/unit/engine/test_replay_chunks_are_equal_across_hash_seeds.py (new)
- tests/unit/engine/test_replay_chunks_are_reproducible.py (docstring only)
- docs/engine/deterministic_execution.md
- docs/engine/contracts/replay_contract.md

## Completion Summary
- AC 1: met for the added-entity run (red before, green after). The no-entity 200-tick run is equal at hash seeds 0 and 7 both before and after the fix on main 9fabe2a8c (no multi-member string set reaches it), so it is a guard.
- AC 2: met. Final hash and all 200 TICK_END hashes are equal against an origin/main control on one real-kernel run.
- AC 3: met. Answered under Assumptions / Open Questions; the defect was already fixed by #1241.
- Independent review: fresh-eyes subagent, OK_WITH_NOTES, no correctness bug. Taken: NaN members are placed by JSON text; doc limits clause (dict insertion order and the `str()` fallback are not normalised); the test proves the child hash seeds differ and kills children if the parent stops; the DET-PORT-0 label is kept. Not taken: the test's dependence on the working directory, which matches the sibling test.
- Known gap: parity row INFRA-444 still says "at one PYTHONHASHSEED". It is left for the milestone ledger update per the dispatch and named in the PR body. Chunk bytes change once against older runs.
