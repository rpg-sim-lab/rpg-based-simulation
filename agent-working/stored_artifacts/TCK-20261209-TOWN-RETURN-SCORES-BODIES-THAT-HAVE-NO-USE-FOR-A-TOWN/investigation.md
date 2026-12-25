---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN
artifact_type: investigation
date: 2026-12-25
tags: [strategy]
---

# Investigation (source read, main 859499e69)

- `TownScorer` scores every body and targets `state.town_center`; no property gate.
- `GuildNeedScorer` gives `visit_utility` to any body with a free project slot and takes `nearest_building(..., "town_hall")`. In q559 (rpg-planner's read) an idle wolf walked about 125 tiles on it.
- `serves(state, body, building)` (src/engine/serves.py) already is "keeps coin, and the faction holding the place is not hostile"; `nearest_serving` picks the nearest such building. Goblins and orcs keep coin, so hostility is what stops them.
- `GuildJoinScorer` already scores 0 unless the occupation declares a guild; unchanged.
- `is_settlement(region, settings)` is in src/engine/known_places.py, settings from `perception_settings()`. known_places imports serves, so serves must not import it at module level.
- #1353 (head 33add448b, open) makes `TownScorer` score 0 when `state.town_center` is None, in the same function.
