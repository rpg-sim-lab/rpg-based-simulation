---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
artifact_type: test_plan
tags: []
---

# Test plan

Scoped runs, one at a time, `--basetemp` under /data/vboxuser.

- Update: only `occupation_set` is not a no-op; merge keeps the later write and preserves on None.
- Patch: applied through `IdentityPatch`; None leaves the label.
- CHANGE_OCCUPATION and coming of age each set both fields; `role_set` equals the written role's legacy role.
- A destination with no declared content role writes neither field.
- Static: no `occupation_set` built from an EntityRole name.
- Round trips: replay form, `WorkerResult`, checkpoint.
- Existing: test_intents, test_occupation_change_scorer, test_coming_of_age_archetype_choice, test_lifecycle, test_identity_update, test_component_patches, the occupation reachability test, the role_set guard, determinism suite and digest pins.
- Behaviour kit (D76 floor + G1) only after the lead grants the host slot.
