# Doc drafts (rpg-implementer-ubuntu, 2026-12-06): TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD

Two edits, exact before/after. NOT applied. docs/engine is my lane; docs/guidelines/intentional_divergences.md is unowned (lead: edit 2.30 in this batch after the yes). No Bible text. No parity ledger entry names escort spawning (the world_dynamics.yaml mentions are the hazard_kind history only).

## 1. docs/engine/known_limitations.md, section 1.7 (lines 112-120)

BEFORE:
```
### 1.7 Gate worlds: escorts spawned on overlapping hazard tiles
- **Some caravan escorts still die at the start.**
  - The caravan escort (`merchant_caravan`, spawn region bandit_road) is drawn from bandit_road's whole rectangle.
  - In crowded_frontier and frontier_living_world, some of those tiles resolve by region precedence to goblin_camp (hazard 3.0) or old_mine (2.0).
  - With bandit_road's hazard at 0 (`TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`), 5 of 30 escorts in the gate cells still start on such a tile and are lost to the hazard at t3-t5:
    - goblin_camp: s45 id 20 and s46 id 21, both worlds;
    - old_mine: frontier_living_world s43 id 20.
  - Executed: `/mnt/data2/rpg-measure/caravanguards/chain_guard_trace_v2.log` sha256 7dc98309 and `chain_strip_occupants.log` sha256 94bc73bb.
  - The spawn draw is fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`.
```
AFTER:
```
### 1.7 Gate worlds: escorts spawned on overlapping hazard tiles (fixed)
- **Fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`; kept as the record of the cause.**
  - The caravan escort (`merchant_caravan`, spawn region bandit_road) was drawn from bandit_road's whole rectangle. 9 of 30 escorts in the gate cells started on a tile another region owns by precedence:
    - 5 on hazardous tiles, lost to the hazard at t3-t5 even with bandit_road's hazard at 0 (`TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`): goblin_camp (hazard 3.0) s45 id 20 and s46 id 21 in crowded_frontier and frontier_living_world; old_mine (2.0) frontier_living_world s43 id 20;
    - 4 on trading_hometown tiles (hazard 0, so no early death): frontier_living_world and urban_political s42 ids 20 and 21.
  - Executed: `/mnt/data2/rpg-measure/caravanguards/chain_guard_trace_v2.log` sha256 7dc98309 and `chain_strip_occupants.log` sha256 94bc73bb.
  - The caravan now spawns in `trade_road_waystation`, a hazard-free 30x2 strip (40,58)-(69,59) inside bandit_road that no other region overlaps (module `bandit_road_trade_pressure`; recipe `merchant_caravan`). A compile-only check over the 7 composing worlds x seeds 42-46 found all 4 caravan bodies per cell in the strip, no other body, resource or building moved, and no escort off its own region.
  - Limit: the strip was chosen and checked against seeds 42-46 only. The other off-region bodies corpus-wide (238 of 1870 in that read, merchants and scouts among them) are not touched: a corpus-wide spawn-only-on-own-region rule needs a per-overlap audit.
  - The caravan bodies' start positions and the world state hashes moved in all 7 worlds; the corpus scores that moved are in 1.8.
```
(1.8 is the existing "Corpus scores moved by the caravan road fix" section; the re-measure ticket TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED owns its numbers. If you prefer, drop the last bullet's second clause.)

## 2. docs/guidelines/intentional_divergences.md, section 2.30 (line 610-614, the "Not fixed by this change" bullet)

BEFORE:
```
  - **Not fixed by this change:** 5 of 30 escorts in the gate cells start on a tile that resolves to another hazardous region by precedence, and are still lost to its drain.
    - 4 on goblin_camp tiles (3.0, 30 per tick): crowded_frontier and frontier_living_world, s45 id 20 and s46 id 21, gone at t3-t5.
    - 1 on an old_mine tile (2.0): frontier_living_world s43 id 20, gone at t5.
    - The escort spawn draw is fixed by a follow-up ticket (`TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`).
```
AFTER:
```
  - **Fixed by a follow-up** (`TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`): the hazard fix above left 5 of 30 escorts in the gate cells on a tile that resolves to another hazardous region by precedence (still lost to its drain), and 4 more on trading_hometown tiles (hazard 0), 9 in all.
    - 4 on goblin_camp tiles (3.0, 30 per tick): crowded_frontier and frontier_living_world, s45 id 20 and s46 id 21, gone at t3-t5.
    - 1 on an old_mine tile (2.0): frontier_living_world s43 id 20, gone at t5.
    - 4 on trading_hometown tiles (0): frontier_living_world and urban_political, s42 ids 20 and 21.
    - The caravan (merchants and escorts) now spawns in `trade_road_waystation`, a hazard-free caravan stop inside bandit_road (not a safe zone: bandits may attack there). Compile-only check, 7 worlds x seeds 42-46: 0 escorts off their own region; checked on those seeds only.
```
