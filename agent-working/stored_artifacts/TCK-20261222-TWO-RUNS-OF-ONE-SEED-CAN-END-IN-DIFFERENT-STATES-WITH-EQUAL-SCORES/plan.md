---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES
artifact_type: plan
tags: [determinism]
---

# Plan

Written at close (2026-12-23) from the ticket and the executed results; not written before the work.

- Hold the transaction ids as dict keys in both writers: first-seen order, duplicates dropped, nothing sorted.
- Leave int id sets as they are.
- Record divergence 2.283 and SUB-405. No mechanics chapter states an order for these ids, so none changes.
- Revert: the PR. No stored field changes.
