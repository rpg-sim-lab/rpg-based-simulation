---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH
phase: open
date: 2026-12-25
tags: []
---

# Investigation

Read at HEAD `173595a10` (origin/main `3f40724c9` plus the split-stack branch, which differs in `src/` only in `src/core/inventory.py`; `place_stacks` exists only there). Nothing was run; kernel measurements are the ticket's.

## Tick order that matters

- Interaction routing emits loot intents (`src/engine/pipeline.py:348-349`); `resource_transactions` resolves them (`:391`), then leaves decayed corpse goods and rises (`src/engine/pipeline_phases/resources.py:27-28`).
- `lifecycle` rules deaths later (`pipeline.py:428`) and resolves the estate in a second `resolve_all` (`pipeline.py:589-597`).
- The corpse is built by the apply step, when `combat.alive` flips (`src/engine/apply_plan.py:395-400`), with the whole inventory plus body meat.
- Passive starvation is recorded in the apply step (`src/engine/apply.py:167-172`). Lifecycle reads it from the next tick (`lifecycle.py:352`).

## Findings

- Killed, DEFEAT, hazard: ruled at tick N before the corpse exists. The heir takes first; the corpse gets what is left in the bag.
- Starved: the corpse takes the bag at tick N (`apply_plan.py:397-400`). At N+1 the estate is read from an empty bag (`lifecycle.py:55-75`). If it were read from the corpse instead, a loot or meal at N+1 would resolve first (`pipeline.py:391` is before `:428`).
- Old age: `combat.alive` stays True, so no corpse; a refused or unclaimed estate stays on the record.
- INHERIT is all or nothing (`src/core/conservation.py:143-160`): one `inventory_full` refusal keeps everything.
- `place_stacks` already returns `(bag, left_over)` (`src/core/inventory.py:89-108`).
- Coin can lie on a tile: `GroundItemState.gold`, a purse with `item_id=""`, `quantity=0` (`src/core/models/world_records.py:73-91`), made by `corpse_remains` (`src/engine/corpse_goods.py:30-51`). `total_coin` counts it (`src/core/treasury.py:79-86`).
- A body acts on one thing per tile, the last ground item before any corpse (known_limitations line 24).
- Heir choice checks `lifecycle.active` only (`lifecycle.py:195`), so a heir dying on the same tick, or starved and not yet ruled, can be chosen. A heir set by hand is not checked at all (`lifecycle.py:239`, `:257`).
- Equipping writes only the slot (`src/core/equipment.py:225-245`), so worn gear stays in the inventory and is part of the estate. Heirlooms are a declared id list with their own CHEST grant (`lifecycle.py:72-74`).

## Docs that are wrong or become wrong

- `docs/mechanics/05_world_evolution.md:217` names only `OLD_AGE` and `COMBAT`; `:244-245` says an estate with no heir stays untransferred.
- `docs/engine/known_limitations.md:103` states this defect.
- `docs/mechanics/03_economic_laws.md:83` says meat is left "at death, whatever the cause"; old age makes no corpse, so none is left (see plan, Q2).
