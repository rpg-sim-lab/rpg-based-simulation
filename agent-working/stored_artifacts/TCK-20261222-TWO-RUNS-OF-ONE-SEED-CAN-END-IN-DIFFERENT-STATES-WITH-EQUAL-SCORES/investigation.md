---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES
artifact_type: investigation
tags: [determinism]
---

# Investigation

Written at close (2026-12-23) from the ticket and the executed results; not written before the work.

- Symptom: a rerun repeated scores but not the full end state on `urban_political` seed 42 (spread run 51050927715).
- q263 (three runs, fixed hash seeds) did not reproduce it. q279 (six runs, hash seed unset) did: 1 of 6 differed, in 2 of 43,230 leaves, two wage ids swapped in `processed_transaction_ids`.
- Writer, by reading: `StateUpdate.merge_many` and `ResourceTransactionSystem.resolve_all` turned a set of strings into a list.
- Readers found only test membership. The other set-to-order sites are tabled in the ticket.
