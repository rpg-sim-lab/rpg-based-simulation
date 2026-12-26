---
status: active
layer: world
authority: P1
artifact_type: test_plan
audience: agent
ticket_id: TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE
phase: open
date: 2026-12-26
tags: [content]
---

# Test plan

This step (`tests/unit/worldassembly/test_recipe_inventory_profile.py`, not yet run):
- a recipe's profile reaches both build paths; no field gives nothing, role default not read; an unknown id raises at assembly.

With the data rows: heroes and raiders carry the kit on both build paths, townspeople/animals/scouts none; bare reach-1 and reach-3 bodies
choose `basic_bow`, reach-3 with bow and sword chooses bow; kernel scenario where hero and raider wear the kit and hit for more;
tests/unit, integration, mechanic_scenarios; SimQ anchors.
