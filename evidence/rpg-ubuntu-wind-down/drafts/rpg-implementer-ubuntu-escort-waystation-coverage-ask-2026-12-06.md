# Ask draft (rpg-implementer-ubuntu, 2026-12-06): one test-expectation line for TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD

For rpg-planner-ubuntu to rule on first, then the owner (bundled with the moved-baseline list via lead). NOT applied: the edit waits for the owner's yes.

## What fails and why
`tests/integration/content/test_resource_region_coverage_corpus.py::test_no_entity_of_any_role_spawns_in_an_unresolved_region_corpus_wide` is red locally on the escorts branch (data edit uncommitted at d9e144669). It asserts that every region an entity spawns in has resource-kind coverage or an explicit accepted-zero-content disposition. The new region `trade_road_waystation` has neither. The 14 entries (7 worlds x 2 caravan populations):

| world | population (role) | region |
|---|---|---|
| crowded_frontier | merchant_caravan_traveling_merchant (merchant), merchant_caravan_frontier_guard (guard) | trade_road_waystation |
| frontier_extended | the same 2 | trade_road_waystation |
| frontier_living_world | the same 2 | trade_road_waystation |
| frontier_marches | the same 2 | trade_road_waystation |
| generated_frontier_3_42 | the same 2 | trade_road_waystation |
| simq_scale_stress_seed42 | the same 2 | trade_road_waystation |
| urban_political | the same 2 | trade_road_waystation |

## The change (1 line + 2 comment lines, in 1 file)
`_ACCEPTED_ZERO_CONTENT_REGIONS`, tests/integration/content/test_resource_region_coverage_corpus.py (frozenset at lines 46-52).

BEFORE:
```
_ACCEPTED_ZERO_CONTENT_REGIONS = frozenset({
    "bandit_road", "goblin_camp", "wolf_den", "deep_forest", "survivor_outpost",
    # TCK-20260915-MECHANIC-VERIFICATION-SCENARIOS: judgement_arena is a deliberately minimal
```
AFTER (3 lines inserted after the "survivor_outpost" line, nothing else changes):
```
_ACCEPTED_ZERO_CONTENT_REGIONS = frozenset({
    "bandit_road", "goblin_camp", "wolf_den", "deep_forest", "survivor_outpost",
    # TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD: trade_road_waystation is the hazard-free caravan stop on the
    # trade road; it has no resource_recipes by design (measured: 0 resource nodes and 0 buildings in it, 7 worlds x seeds 42-46), as bandit_road has none.
    "trade_road_waystation",
    # TCK-20260915-MECHANIC-VERIFICATION-SCENARIOS: judgement_arena is a deliberately minimal
```

## Why this and not coverage
- The test's own rule: "any future new region must get an explicit disposition (catalog fix or accepted-gap allowlist entry)", and extending the set needs "confirm zero physical resource placement (not just an absent source_region_tags entry)". Confirmed by the after-read of the 35 cells (/home/vboxuser/hc-caravan/after.json): resource nodes owned by the waystation = 0, buildings = 0, non-caravan bodies = 0.
- The waystation is a small stop where caravans form up and rest (designer route 9ea2b079). Giving it resource-kind coverage would add resource semantics this fix must not carry.
- It is a stricter-never-weaker change: the assert stays; one region joins the accepted set, exactly as bandit_road did.

## Also for the designer to confirm (my pick, not a ruling)
- Catalog entry `trade_road_waystation` in data/content/world/runtime_regions.yaml: `danger_level: 1` (bandit_road is 2, hometown 0; "not a safe zone"), no `controlling_faction`. I found no runtime reader of the catalog danger_level.

## Evidence
- Frozen compile-only check on 35 cells (7 worlds x seeds 42-46): PASS (140 caravan bodies in the waystation; 0 other bodies, resources or buildings moved; other regions' order unchanged; escorts off their own region 9 -> 0). Result: /home/vboxuser/hc-caravan/check_result.txt. Limit: seeds 42-46 only.
