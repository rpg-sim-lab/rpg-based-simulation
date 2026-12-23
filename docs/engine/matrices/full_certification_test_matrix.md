---
status: active
layer: engine
authority: P1
audience: developer
---

# Concurrent Protocol Verification

Verifies the engine's concurrent work protocol: deterministic packet identity, commit ordering, fallback behavior, and bit-identical equivalence between local and concurrent execution paths.

## 1. Protocol Structure Tests

| Test Case | Input Condition | Expected Law | Regression Caught |
| :--- | :--- | :--- | :--- |
| `test_deterministic_packet_id` | Repeated runs | Packet IDs match exactly for same work items | Identity drift across runs |
| `test_sorted_neighbor_canonicality` | Unordered neighbor sets | `neighbor_view` list is identical and sorted | Context order nondeterminism |
| `test_result_traceability` | Valid execution | `source_packet_id` matches request | Orphan or leaked results |

## 2. Commit Law Tests

| Test Case | Input Condition | Expected Law | Regression Caught |
| :--- | :--- | :--- | :--- |
| `test_duplicate_result_rejection` | 2 results for same entity | Validation error on second result | Multiplicity leakage |
| `test_commit_ordering_invariance` | N results in different arrival times | Authoritative hash is identical across runs | Thread-race ordering drift |
| `test_priority_inclusive_sort` | Same-entity, different work classes | Sort matches class-priority mapping exactly | Priority inversion |

## 3. Fallback & Failure Tests

| Test Case | Input Condition | Expected Law | Regression Caught |
| :--- | :--- | :--- | :--- |
| `test_queue_saturation_fallback` | Packets > Queue Depth | Remaining packets execute locally and sort normally | Saturation hang or ordering gap |
| `test_worker_failure_no_op` | Worker exception | Result status FAILURE; authoritative no-op | State corruption on crash |
| `test_no_retry_on_failure` | Failed worker result | No local retry for same entity in same tick | Duplicate work attempts |

## 4. Authoritative Equivalence Proof

| Test Case | Input Condition | Expected Law | Regression Caught |
| :--- | :--- | :--- | :--- |
| `test_local_vs_concurrent_identical` | Seed + Profile | Final state hash is bit-identical (local vs `workers=4`) | Concurrency semantic drift |
| `test_the_sequential_and_the_concurrent_executor_give_the_same_world` (`tests/integration/kernel/test_executor_equivalence_long.py`, `extra_slow`) | Gate world + seed, live sequential and live concurrent arms, governor and audit pinned, worker count pinned by the profile | The canonical hash AND the content of every entity and state field (`timeline` excluded: wall-clock noise) are equal every 100 ticks over 2000 ticks, 1500 on frontier_living_world s44 (crowded s45's hash split at t2051-2100 lies past the horizon and is recorded as evidence only) and no worker `FAILURE` no-op occurs; strength limited by the digest (`TCK-20261103-STATE-DIGEST-MAY-OMIT-FIELDS-THAT-DECISIONS-READ`) | Concurrent path differing from the sequential one late in a run: a per-packet seed read as `context.seed`, flags missing from the packet, a silent default on a packet (`TCK-20261103-THE-CONCURRENT-AND-SEQUENTIAL-EXECUTORS-GIVE-DIFFERENT-WORLDS`) |
| `test_zero_worker_fallback` | `max_workers=0` | Full transparent fallback; hash identical | Local-mode divergence |
