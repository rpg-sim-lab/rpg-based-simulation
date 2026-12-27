---
status: active
layer: world
authority: P1
artifact_type: investigation
audience: agent
ticket_id: TCK-20261226-A-BODY-STARTS-WITH-THE-GEAR-OF-ITS-ROLE
phase: open
date: 2026-12-26
tags: [content]
---

# Investigation (inspected on 4623fca78; nothing run)

- `CompileContextResolver.resolve`, label-only branch: the recipe's `inventory_profile` went into `inventory_seed` only; `starting_gold`
  and `starting_items` stayed empty.
- `WorldEntitySpawner._spawn_legacy_guard` applied no inventory; the classic compile does (`founder_content`).
- No world module or world spec under `data/` sets `inventory_profile` on a recipe (yaml/json grep, resolved dumps excluded), so the code
  change alone changes no body's items. The role field `default_inventory_profile: hero_pocket` is still not read.
- PR #1412 (open): label-only recipes skip archetype resolution and reach the same branch, so the fix holds for `town_hero` heroes. It also
  edits `resolver.py` near the changed lines and `entity_spawner.py`: expect a merge to resolve.
- Wear reflex: `tactical._act_at_hand` puts on one carried item per turn, only when no comparison is due and no meal is at hand. A dressed
  kit therefore takes two such turns (sword, leather); a body struck before them fights unworn.
