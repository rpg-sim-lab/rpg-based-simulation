---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD
artifact_type: investigation
tags: []
---

# Investigation

Written at close, from the trace made before the code.

- The tile picker skips an item id that `InventoryService.unknown_item_ids` rejects (since #1347), without counting it.
- By reading: worldbuilding, worldassembly, worldmodules, worldgeneration and content build no ground item, chest or corpse. Ground items and corpses are made during a run (`corpse_goods`, `apply_plan`); nothing builds a chest. Node yields are the only authored item ids.
- A yield is settled in `compiler._resource_profile`: assembly profile, else the resource registry, else the resource type. The last one can produce an id that was never an item.
- Importing `src.core.registries` seeds the item registry, and the compiler imports it.
- The 16 catalog resources at check time all yield a catalog item.
