---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER
artifact_type: investigation
tags: [determinism, observability]
---

# Investigation

## Open question: does the order of `processed_transaction_ids` reach state or a digest?
Yes, it did. `apply.py` extends the durable `WorldState.processed_transaction_ids` list with the update's list in its order. That is already fixed on main by #1241 (TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES, SUB-405, divergence 2.283): `StateUpdate.merge_many` and `ResourceTransactionSystem.resolve_all` keep first-seen order with `dict.fromkeys` and dict union. No new defect. `replay_form` therefore does not sort it: the replay copy must show the committed order (agreed with rpg-planner-ubuntu, 2026-12-24).

## Where the hash order reaches the chunk bytes
`ReplaySink._clean_for_json` wrote `set`/`frozenset` in iteration order. Seen on main 9fabe2a8c (frontier_living_world, seed 42, two newborns at tick 1): `entities_add[].identity.traits` was `['keen','brave','swift']` at one hash seed and `['brave','keen','swift']` at another, and `chunk_0000` differed. `dirty_set.region_ids` (a `Set[str]`) differed at c0d9f5d3f per the ticket; at 9fabe2a8c a 200-tick run with no added entity writes no string set with two or more members, so hash seeds 0 and 7 give equal chunks there even before the fix.
