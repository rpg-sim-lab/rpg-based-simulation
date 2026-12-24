---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER
artifact_type: test_plan
tags: [determinism, observability]
---

# Test plan

- `tests/unit/engine/test_replay_chunks_are_equal_across_hash_seeds.py` (new):
  - two child processes at PYTHONHASHSEED 0 and 7, two newborns staged, 12 ticks: byte-equal chunks, equal TICK_END hashes, equal final digest. Fails before the fix (chunk_0000 differs).
  - the same with no added entity over 200 ticks (two chunks): a guard, already equal before the fix on main.
  - unit: string sets sorted; a mixed set sorts in one type-stable order with no TypeError; lists keep their order.
- `tests/unit/engine/test_replay_chunks_are_reproducible.py` and all of `tests/unit/engine` stay green.
- Evidence: one real-kernel run (frontier_living_world, seed 42, 200 ticks, per-tick digest on), branch against an archived origin/main tree as control: final hash and all 200 TICK_END hashes equal.

## Proof Plan
- level: unit plus a two-process real-kernel scenario
- proof kind: red-then-green regression and hash-equality control
- oracle source: byte equality of chunk files across hash seeds; CanonicalStateHasher digests from origin/main as control
- expected effect: chunk bytes equal across hash seeds; state hashes unchanged
- selected commands: `python -m pytest tests/unit/engine/test_replay_chunks_are_equal_across_hash_seeds.py tests/unit/engine/test_replay_chunks_are_reproducible.py`; `python -m pytest tests/unit/engine -n 3`
