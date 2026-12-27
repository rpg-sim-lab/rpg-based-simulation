---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR
phase: done
date: 2026-12-27
tags: []
---

# TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR

## Title
A body that cannot pay for a bed goes and sleeps somewhere else, and does not hold the inn's door

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 6; src S; layers 2

## Request Summary
Found from the daily batch 52007441323 (main 1e02979e1) against 51892200015 (0ae0b5e41), after the lead reported that collapses (5,654 -> 12,031) and refused rests (2,946 -> 6,938) doubled.

Measured from the review records:
- An inn is used from its four orthogonal tiles. In hero_guild_routing (both seeds) and resource_dense_basin s42 all four are held 97-100% of the time from tick 2400 to the end; sandbox_world is held 48-98%. The older batch had 0-83% there.
- 85-96% of the time the holder has less than the 10 coin a bed costs. On average 2 to 6 other bodies wait within 6 tiles with a hunger or sleep goal and enough coin for it. Example: hero_guild_routing s42, body 12 has 225 coin and keeps a hunger goal beside the inn from about tick 4200 to the end.
- People were lodged in the inn 1.8% (s42) and 3.4% (s43) of their time, against 11.6% and 7.9% in the older batch. The beds were not what ran out.
- Sleep goals that end within 12 ticks happen almost only on a door tile (4,227 at a door, 73 elsewhere, in 14 runs). Per 10,000 body-ticks they rose in 13 of 14 runs, for example 13.8 -> 31.2 and 18.9 -> 52.2.

Cause of the loop, from the code and one followed body (hero_guild_routing s42, body 8, on tile (40,32) from tick 3456 on): with no bed it can pay for, the sleep goal's target is `rest_here`, the tile the body stands on, described as "always open". The first execution of a REST in reach of a building with beds is refused when that building has no bed for the body, and "cannot pay" counts as no bed. The sleep goal ends way-closed, the body has no goal, and the next choice is `rest_here` on the same tile. It repeats until the body collapses on the door.

Not proven: why the loop became more common. It existed before. More townspeople alive (202 -> 351) and beds chosen from memory (#1407) are both candidates.

## Scope
1. The sleep goal and the REST act agree: a body is never sent to rest on a tile where its rest is refused.
2. A body with no bed that it can use, standing at a service door, goes to rest on a tile that is no service door.
3. The same rule for every kind and every building with beds; no inn-only or coin-only exception.

## Out of Scope
- Holders that are awake with another goal, and queues at other doors: TCK-20261223-BODIES-STANDING-ROUND-A-GUILD-DOOR-KEEP-OTHERS-FROM-FINISHING-THEIR-VISIT and TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS.
- Prices, wages and the number of beds.

## Acceptance Criteria
- Real-kernel scenario, two kinds: a tired body with too little coin on an inn's door tile sleeps on another tile and does not collapse on the door; a body that can pay gets in. Red before the change.
- Control: a body that can pay and has a free bed still lodges; a tired body away from any inn still sleeps where it stands.
- After the merge, the next daily batch shows the share of time with all four doors held and the count of refused rests, next to the numbers above.

## Related Tickets
- TCK-20261223-BODIES-STANDING-ROUND-A-GUILD-DOOR-KEEP-OTHERS-FROM-FINISHING-THEIR-VISIT
- TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS
- TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE (done)
- TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER (done; made "cannot pay" count as no bed)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md 2.155, 2.227, 2.267

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR/plan.md

## Related Code Areas
- src/ai/goals/scorers.py (SleepScorer, RecoverScorer)
- src/engine/building_services.py (with_service, no_bed_in_reach)
- src/engine/tactical_rest.py
- src/engine/service_reach.py

## Assumptions / Open Questions
- RULED by rpg-designer 2026-12-27: (a), the rest goal names the nearest allowed tile; details in the plan. (b), a body with no business left at a door leaves it, waits for a table of the awake door holders after this change.
- Divergence number 2.319 is reserved.

## Durable state, lifecycle and clocks
None expected: the target tile is part of the existing objective.

## Problem
A tired body without coin on an inn's door tile is told to rest there (src/ai/goals/scorers.py:139 on main 1e02979e1) and refused there, over and over. It blocks the inn for bodies that can pay, so they neither eat nor sleep in a bed.

## Approach
See plan.md. One predicate for "may I rest on this tile", read by the goal and by the act.

## Revert Path
Revert the PR.

## Implementation Notes
Step A (plan steps 1-4). New `src/engine/rest_tile.py` (`may_rest_at`, `rest_tile_for`); `no_bed_in_reach` takes a tile; the tile search is `lodging.nearest_tile`, used by `leave_tile` too.
`tactical_destinations._nearest_open_tile` is not reused: it orders by square ring then (x, y), so sharing it would change flight results.
`rest_tile_for` takes the project kind (walk-record purpose, kept tile); the adventure route asks with `ProjectKind.RECOVERY`, the kind its record is stored under, and keeps its objective's position.

Step B (plan steps 5-8): `repoint_resting_step` moves one project between `rest_here`, `rest_spot` and a bed; a non-current resting record is taken up under either resting id (`_resting_record_taken_up`).
The REST act starts a rest only where `may_rest_at` is true (a held sleep goes on). `_reach_location_step` walks the last step onto a `rest_spot`. No walk target for a sleeper or lodger on a `rest_spot`.
`test_rest_in_place.py`: the market row now expects no rest, because a market's door is a door tile under the new rule; a control one tile off still rests.
Texts: Bible ch04, divergence 2.319, mechanism `attributes_biology`.

Existing tests changed: `test_recover_goes_only_to_a_bed_in_reach.py`, the `cannot_pay` and `no_coin_trait` rows and the all-beds-held test move the inn from 2 to 3 tiles off, because at 2 the body's own tile has no door clearance and it now walks.

## Test Summary
Host jobs, no marker filter. q916 on c79ab545d: 9,373 passed, 3 skipped, 5 xfailed, 4 failed; it ran all of tests/mechanic_scenarios and tests/architecture, the unit tests of the touched domains and tests/integration/strategic. q918 on d38119351: 3,661 passed, 3 skipped, with those 4 green, mypy gate 0.
Red before: q914, the nine new scenes on main 1e02979e1, all nine failed (asleep on the door, refused again and again, or never off it).
The four failures were two guard lists (a field name read as the true map, renamed; the door distance 1, ruled not_tuning) and the control of one scene, which did not accept the inn's own tile.

## Files Changed
- tests/architecture/tuning_literal_allowlist.yaml
- src/engine/rest_tile.py (new), src/engine/{lodging,building_services,sleep_debt}.py
- src/ai/goals/{scorers,adventure_scorer}.py, src/core/strategic.py, src/content/{schema,activity_settings}.py
- data/content/strategy/activity_settings.yaml
- src/ai/goals/live_record_route.py, src/engine/{tactical_rest,tactical_objective}.py, src/strategy/resting_in_place.py, src/systems/strategic_systems/intelligence.py
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md, registries/mechanisms.yaml
- tests/unit/engine/{test_rest_tile,test_rest_in_place}.py, tests/unit/strategic/test_{a_body_with_no_bed_chooses_to_rest_where_it_stands,recover_goes_only_to_a_bed_in_reach}.py
- tests/mechanic_scenarios/test_a_body_with_no_bed_sleeps_away_from_the_inns_door.py

## Completion Summary
A body with no bed it can use no longer rests on an inn's door tile. It rests where it stands when that tile is allowed, else it walks to the nearest allowed tile, two from every door when there is one. The goals and the REST act read one refusal test. A sleeper or lodger is not moved, and a body that can pay still gets the bed.
Open: whether the inns are free again in the daily batch (Watch line). An awake holder of a door with another goal is not moved; rpg-designer rules on it from a table after the next batch.
