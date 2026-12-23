---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES
artifact_type: test_plan
tags: [determinism]
---

# Test plan

Written at close (2026-12-23) from the ticket and the executed results; not written before the work.

- `tests/unit/resource/test_processed_transaction_ids_keep_first_seen_order.py`: order and duplicate drop for both writers; fails on base, passes on head.
- Unit tests, mypy and code-health gates on head (host job q291).
- End state of `urban_political` seed 42 at 1,000 and 2,000 ticks under three hash seeds (q291).
- Engine fingerprint of the 81 anchor keys, base against head (CI run 51218453328).
