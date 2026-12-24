---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER
artifact_type: plan
tags: [determinism, observability]
---

# Plan

1. `src/engine/replay_sink.py`: `_clean_for_json` writes a `set`/`frozenset` as a sorted list. Members are cleaned first, then sorted by `_set_member_sort_key`: numbers by value first, then everything else by its compact `json.dumps(sort_keys=True)` text, so the order is total and never compares a str with an int. Lists and tuples keep their order.
2. No change in `StateUpdate.replay_form` and no sorting in the simulation; `src/engine/economy.py` untouched (scope change, see investigation).
3. Docs: drop the "at one PYTHONHASHSEED" limit from `docs/engine/deterministic_execution.md` and `docs/engine/contracts/replay_contract.md`; fix the `replay_form` docstring and the sibling test docstring. `docs/parity_ledger` left alone (INFRA-444 is named in the PR body).
