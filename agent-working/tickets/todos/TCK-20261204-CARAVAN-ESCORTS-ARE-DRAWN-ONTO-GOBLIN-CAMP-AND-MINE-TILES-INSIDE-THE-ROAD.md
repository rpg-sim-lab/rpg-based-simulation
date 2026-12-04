---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD

## Title
Caravan escorts are drawn onto goblin-camp and mine tiles inside the road's rectangle, so 5 of 30 still die early after the road hazard goes to 0

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner as the follow-up to TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION (owner (a) #1045 7410095274 item 2; the order is in a pending owner ask, caravan_spawn_tile_method_owner_ask.md, 0edf149f).

The compiler draws a population's spawn tiles from its spawn region's full bounds (compiler.py:709-712). The caravan's region is bandit_road (the merchant_caravan recipe's preferred_regions[0], trade_road → bandit_road). Where goblin_camp (crowded, frontier) or old_mine (frontier) win over bandit_road, an escort spawns in that region: goblin_camp drains 30 per tick, so it dies at t3-t5, even with the road at hazard 0 (lane B: strip read 94bc73bb and trace 7dc98309, executed). 5 of 30 gate-cell escorts are affected: 4 on goblin_camp tiles (crowded and frontier s45 id 20 and s46 id 21, gone at t3-t5) and 1 on an old_mine tile (frontier_living_world s43 id 20 at (44, 60), 20 per tick, gone at t5; old_mine keeps its hazard after the road goes to 0).

rpg-designer (drafts d709a6a3) rules out changing region precedence, because a camp-spawned body belongs to its camp. Fix the draw, not who owns the tile.

## Scope
Per rpg-designer's method pick (pending) and lane B's inspection:
- (data) a small road region the caravan spawns in, clear of the overlaps (with its intended semantics named), and the recipe pointed at it; or
- (code) spawns land only on tiles that resolve to the spawn region, with a pre-registered compile-only read in which only the misplaced escorts may move. Anything else moving is a stop.

## Out of Scope
Region precedence changes. The drain rule (TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN).

## Acceptance Criteria
1. No gate-cell escort spawns on a tile that resolves to a region other than its own (executed read).
2. Only the bodies the chosen method names move, shown by a compile-only read.
3. Any moved gate baseline is its own owner ask with measured numbers.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN.

## Related Docs
docs/guidelines/intentional_divergences.md 2.30.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses).

## Related Code Areas
src/worldbuilding/compiler.py; src/worldbuilding/resolver.py; data/content/entities/populations.yaml; data/worlds modules

## Assumptions / Open Questions
rpg-designer's route ruling (drafts 9ea2b079): a data waystation region, trade_road_waystation (a small hazard-free caravan stop on the trade road where caravans form up and rest; not a safe zone, since bandits may attack there), registered in the catalog and pointed from trade_road's preferred_regions. A pre-registered compile-only read accepts only if exactly the 4 caravan bodies change their t0 region, each to the waystation; anything else is a stop. F2-b (spawn only on own-region tiles) is a corpus-wide world rule needing a per-overlap audit, kept as a note, not this fix. The owner rules on the order (ask 0edf149f).

## Durable state, lifecycle and clocks
None expected.

## Problem
Escorts spawn on camp and mine tiles inside the road rectangle.

## Approach
Fix the draw per the design pick, checked by a compile-only read.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
