---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH
phase: open
date: 2026-12-25
tags: []
---

# Test plan

## Real-kernel scenario (new, `tests/mechanic_scenarios/`)

Shared runner (`tests/helpers/scenario.py`), `compile_world("frontier_living_world")`, seed 42, default flags. Goods wood 7, 8, 13 and iron_ore, plus 5 coin. Two body kinds (goblin, human), heirs set by hand.

| Arm | Cause | Heir | Expected |
|---|---|---|---|
| killed | 1-HP human among goblins | room | heir has all; corpse holds none of the estate |
| starved | goblin, hunger at the line, hp at its last | room | same as killed, ruled at N+1 |
| starved, little room | goblin | one free slot | heir: what fits and the coin; rest on the corpse, meat on the corpse only |
| old age, little room | goblin | one free slot | heir: what fits and the coin; rest on the tile |
| old age, no heir, no bond | human | none | stacks and a purse on the tile |

Every arm:

- Wood, iron_ore (entities, buildings, storage, chests, corpses, ground) and `total_coin` equal before and after.
- The dead record holds no items and no coin.
- `check_setup` asserts the staged cause, the free slots and the heir; the death record's cause is the intended one.
- Every leftover is picked up: a picker with room stands on the tile and works the real interaction channel (progress 9, as the looter scene in `test_split_stack_transfers_conserve_goods.py`), once per record, until nothing of the estate is left on corpse or tile.

**Control on old code:** run the new file on origin/main before the fix and paste the result in the ticket. Expected to fail for the starved and old-age arms, pass for killed with room.

## Unit

- A looter's CORPSE intent on the death tick is refused for a killed and for a starved body (at N and at N+1), and the heir still gets the estate.
- A meal aimed at the starved body at N+1 finds no corpse.
- Heir dead on the same tick (killed, old age): takes nothing (pending Q1).
- Weight limit (not only slots): partial take by weight.
- Starved and max age on the same ruling tick: corpse, no tile drop.
- Alive drop with no record and no passive cause still makes a corpse on that tick.
- Drop ids do not collide with a corpse-decay drop on the same tick.

## Commands

Scoped: `tests/unit/resource tests/unit/progression tests/unit/engine tests/unit/observability tests/mechanic_scenarios tests/integration/campaigns/test_lineage_dispatch_deterministic_kernel_tick.py`, then `-m "not slow"` for hash and golden movement. Clean up own run ids only.
