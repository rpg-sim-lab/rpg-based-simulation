---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS
artifact_type: test_plan
tags: [observability, engine]
---

# Test plan

New file `tests/unit/engine/test_replay_manifest_reports_lost_ticks.py`:
- Manager-level: ticks with no emit become ranges (one gap, two gaps, gap at the end); a kept emit closes a range; `EVICT_OLDEST` overflow raises `evicted_events` and not `dropped_events`; `TRUNCATE_NEWEST` overflow raises `dropped_events` only; a sink whose `persist_chunk` returns False, and one that raises, each raise `failed_chunk_writes`; a skipped final rotation sets `final_rotation_skipped` and `events_not_written`; chunk ranges use the ran-tick label and the last chunk ends at its last tick.
- Real kernel (small world): governor patched to return the SURVIVAL policy for ticks 10..19 → `ticks_without_replay == {"ranges": [[10, 19]], "total": 10}`; control run without the patch → `{"ranges": [], "total": 0}`; `no_replay` flag → no chunk files and every tick listed.
- Run before the change: the SURVIVAL test fails (no field).

Existing tests to run: `tests/unit/kernel/test_replay_chunk_rotation.py`, `tests/unit/kernel/test_replay_pressure.py`, `tests/unit/engine/test_replay_chunks_are_equal_across_hash_seeds.py`, `tests/unit/engine/test_replay_chunks_are_reproducible.py`, `tests/unit/engine/test_replay_digest_cadence.py`, `tests/unit/core/test_non_blocking_io.py`.

Evidence (#1093 8024911069): one real-kernel scenario at default flags on main and on the branch, same world, seed and PYTHONHASHSEED: chunk sha256 list and final state hash equal; the branch manifest's new fields shown; ~10 result lines in the PR body.
