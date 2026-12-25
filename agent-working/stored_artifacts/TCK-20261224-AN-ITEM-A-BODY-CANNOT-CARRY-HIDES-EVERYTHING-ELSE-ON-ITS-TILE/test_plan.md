---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE
artifact_type: test_plan
tags: []
---

# Test plan

Scenario tests on tests/helpers/scenario.py (guide tests/mechanic_scenarios/README.md); unit tests under tests/unit/engine/.

- S1: a person and a non-person with full inventories on a tile holding a purse, an older item that fits, a newer item that does not fit, and a corpse with coin. Each takes the coin, then what fits; it never channels on the item that does not fit. Check final coin and goods per body, and total coin before and after (conservation).
- S2 (control): the same tile with a body that has room for everything; it takes the same as on main.
- U1: `can_take` agrees with `enforce` on every refusal kind (empty node, node yield does not fit, corpse with nothing, item does not fit, unknown id) and writes no counter.
- U2: a node whose yield does not fit is skipped and the items behind it are offered.
- U3: the order key: newer dropped_tick first; same tick, purse first; then higher id; independent of dict insertion order.
- U4: risen-path goods (purse inserted first) are offered purse first.
- U5: held target: a body mid-channel on an item keeps it when a newer item lands, and finishes.
- U6: nothing takeable: no target; the scenario records what the body does next.
- U7: loot_refusal and `_target_at` agree (extend tests/unit/ai/test_food_observation.py).
- H1: sequential and parallel runs give equal state hashes on a world with two items on one tile.
- R1: a tile with an older purse and a newer item, saved and restored, offers the same thing as before the save; canonical data carries dropped_tick and source_entity_id for items.
- Pins: list the hash pins that move at commit 1 and at commit 2.
- Regressions: tests/unit/resource/, tests/unit/engine/test_decayed_body_leaves_its_goods.py, tests/unit/ai/test_food_observation.py, the interaction and spatial-query tests, tests/architecture/test_phase18_import_boundaries.py.
