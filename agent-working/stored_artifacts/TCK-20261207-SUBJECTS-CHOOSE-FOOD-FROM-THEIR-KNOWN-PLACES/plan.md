---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES
tags: []
---

# plan: TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES

Written at open (2026-12-07), a stub: the working plan is /mnt/data2/rpg-measure/known-places/s2a_plan_v6.md (sha256 d677db2c…52bf1; designer PASS); this file is filled in as the slice lands.

## Designer ruling on gone / depleted / diet (rpg-designer, relayed by rpg-planner 2026-12-07; inspected on 830d71e13; no new field, no owner ask)
1. DEPLETED: food_visible means "whether food shows". node_sign: food_visible = (kind is food) AND remaining_charges > 0 AND cooldown_remaining <= 0 (the "harvestable now" test the readers use today). carcass_sign: food_visible = (declared) AND any item with quantity > 0 (any food counts; diet stays the reader's filter). Written only by perception or arrival; a regrown node is re-learned on re-sight. node_sign's docstring says whether food shows, never how much.
2. GONE: not open=false (open means "functional"). The writer REMOVES the record when the subject perceives the place's tile empty, through the same typed path as eviction (remember returns the memory without it). "Perceives empty" = on arrival (the tile itself), or on a perception tick when the tile is within DEFAULT_RADIUS and that class's sight gate would admit it at that distance; scent-only does not count. A building present but not functional keeps open=false. Test: carcass seen, decays, subject re-perceives the tile -> record gone; subject out of range -> record kept.
3. DIET: nodes read the static yields_item (flagged in the PR; prefer resolving from place_kind through content if a mapping exists). Carcasses: NEVER read the live corpse from afar; usability comes from the key carcass:<dead kind>: the meat item that kind leaves (static content), can_eat it, and not the subject's own species. Live items are read only through perception or arrival.

## Measure plan additions (rpg-planner / designer, 2026-12-07)
- R2 carcass report also counts `carcass:unknown` keys per gate world; the S10 states that count (it settles the stale observability/event_shapers.py:1349 comment "dead entities are removed from entities" with real data; the code read says dead entities stay in state.entities).
- nearest_inn's crash-guard filter: count, per gate world, how often a known inn is skipped because its building no longer stands in state.buildings (the building walk is over state.buildings). If > 0 file a follow-up (a position-only target); if 0, disclose it.
- GATHER_RESOURCE reach count at adventure_scorer.py:169 per gate world (> 0: follow-up ticket for a charge fraction on KnownPlace, an owner ask).
- Disclosures in the S10: (a) a body knowing no inn has no WORK_SHIFT way, next to the hunger rows; (b) adventure depletion factor 1.0 where no fraction is recorded; (c) a non-food node's depletion is learned only through open=False (node_sign) and is read live on arrival.
