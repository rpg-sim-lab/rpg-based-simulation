---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD
artifact_type: plan
tags: []
---

# Plan

Written at close. The approach was agreed with rpg-planner-ubuntu by message before the code (proposal A).

1. `refuse_unknown_yield` in `src/worldbuilding/validator.py`, raising `InvalidWorldSpecError` with world, resource and id.
2. `compiler._resource_profile` calls it on the yield it returns, so profile, registry and fallback are all covered.
3. Not in the compiler module itself: the module and `WorldCompiler` are at their size ceilings. Not in the catalog validator: it sees no world, so not the fallback.
4. Give test worlds and the scenario runner real item ids.
