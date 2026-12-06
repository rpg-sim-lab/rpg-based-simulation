---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD
artifact_type: investigation
---
# Investigation: where the 9 misplaced escorts came from and how the fix was checked
Written at close on 2026-12-06 from the records cited here, not alongside the work. Only facts that a cited record shows.

## The defect
- The compiler draws a population's spawn tiles from its spawn region's whole bounding box (src/worldbuilding/compiler.py, the spawn draw). The caravan (`merchant_caravan`, spawn region bandit_road) therefore spawned on tiles that region precedence gives to other regions.
- 9 of the 30 gate-cell escorts (3 gate worlds x seeds 42-46, 2 escorts each) were off their own region: 5 on hazardous tiles (4 on goblin_camp, 1 on old_mine), still dying at t3-t5 after bandit_road's hazard went to 0, and 4 on trading_hometown tiles (hazard 0, no early death). Records: `/mnt/data2/rpg-measure/caravanguards/chain_guard_trace_v2.log` (sha256 7dc98309) and `chain_strip_occupants.log` (sha256 94bc73bb), as cited in docs/engine/known_limitations.md 1.7.
- The same draw also put other bodies off their region (238 of 1870 in the 35-cell read); those are not changed (see the limit below).

## The check
- A frozen compile-only check on 35 cells (7 worlds x seeds 42-46): /home/vboxuser/hc-caravan/read_cells.py, check_cells.py, before.json, after.json, check_result.txt. Result: PASS; 140 caravan bodies start in the waystation; 0 other bodies moved; resource nodes and buildings unchanged; other regions' order unchanged; gate-cell escorts off their own region 9 -> 0.
- The state hash moved in 35 of 35 cells: /home/vboxuser/hc-caravan/state_hash_moves.md (sha256 ba8f93b2).
- Anchors on the 7 worlds: /home/vboxuser/hc-caravan/anchor_lists.py and anchor_lists.txt. 27 keys: 11 read by a corpus test, 16 not read by one (read only through local data/calibration reports, which CI lacks).
- Measured in the after-read: 0 resource nodes, 0 buildings and 0 non-caravan bodies in the waystation (the basis of the coverage line).

## Limits
- The strip was chosen and checked on seeds 42-46 only.
- A corpus-wide spawn-only-on-own-region rule needs a per-overlap audit; it is a note (F2-b), not this fix.
- danger_level 1 on the catalog entry is the implementer's pick; the owner's yes #1045 7457466703 covers it. No runtime reader of the catalog danger_level was found.
