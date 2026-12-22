---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
artifact_type: plan
tags: []
---

# Plan

Unblocked 2026-12-22 by rpg-planner's (u24) rulings: option A (word for word in the ticket).

1. DONE (f0c1d8831). `IdentityUpdate.occupation_set` (last field), `is_noop`, `merge`, `IdentityPatch.apply`.
2. `RoleDefinition.open_job` (default false), true on exactly `shopkeeper`, `worker` and `guard`; CAT-REL-021 reports two open jobs for one legacy role.
3. One helper, `src/content/open_job.py::open_job_of`: legacy role number in, the role id and its declared legacy role out, or None (none declared, or more than one).
4. Both write sites use it. `ActionIntentAdapter._change_occupation` refuses with `no_open_job_for_role`; `lifecycle._with_first_job` writes neither field. The choosers and the `role_<int>` target are not edited.
5. K3 allowlist gains `src/engine/patches.py`. Tests, Bible ch01/ch04, parity STRAT-375, divergence 2.282, and the P3 party-role ticket.

Registry: `open_job_of` bound under `entity_role`, scope pin 439 (rpg-planner-ubuntu, 2026-12-22).

Not touched: lane A files, R3b files, the role reads in both choosers, `party_composition.py`.
Revert: revert the PR; the field defaults to None.
