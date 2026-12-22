---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
artifact_type: plan
tags: []
---

# Plan

Steps 2-5 HELD on the blocking question (investigation.md); step 1 allowed by rpg-planner-ubuntu 2026-12-22. Steps 1 and 5 hold under any answer; steps 2-4 assume option A.

1. `IdentityUpdate.occupation_set` (last field), `is_noop`, `merge`, `IdentityPatch.apply`.
2. Content: the destination declaration on `RoleDefinition` and on the chosen rows of `roles.yaml`, with the load check.
3. One lookup helper beside `src/content/guild_affinity.py`: legacy role number in, declared role out, or None.
4. Both write sites call it: `occupation_set` = the declared id, `role_set` = that role's `legacy_engine_role`. No declared role: neither field is written, and CHANGE_OCCUPATION fails as it does today. The choosers are not edited.
5. Tests (test_plan.md), Bible ch01/ch04, parity row, divergence entry if measured behaviour moves.

Not touched: lane A files, R3b files, the role reads in both choosers, `party_composition.py`.
Revert: revert the PR; the field defaults to None.
