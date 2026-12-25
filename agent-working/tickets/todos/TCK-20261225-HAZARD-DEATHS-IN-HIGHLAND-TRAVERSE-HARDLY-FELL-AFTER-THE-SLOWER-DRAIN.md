---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN

## Title
Hazard deaths in highland_traverse hardly fell after the slower drain: people stay in the draining land until they die

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-50; layers 2

## Request Summary
Daily batch 51674504298 on main d1641d699, reported by testing-planner 2026-12-25, against proof run 51570909385 (bfb9d6e15, before #1304).

## Scope
- Trace three hazard deaths of people: where they start, why they are in the draining region, what goal they hold while they drain, and whether a way out existed.
- Decide from that: a start tile in draining land (content), a body that does not weigh the drain (cognition), or a world meant to be deadly (record it).

## Out of Scope
The drain's scale and cadence (#1304). Hazard-aware path and goal scoring as a feature.

## Acceptance Criteria
- [ ] The cause of the traced deaths is named, with the world's people at start and at the end on both seeds.
- [ ] Either a fix with a scenario and a control, or a recorded reason why the deaths are right.

## Related Tickets
- TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER

## Related Docs
- docs/mechanics/05_world_evolution.md
- docs/world_rules/space-environment/environment.md

## Related Stored Artifacts

## Related Code Areas
- data/worlds/highland_traverse/
- src/engine/

## Assumptions / Open Questions
One seed on the before side. ENV-08 says settled land and the near edge of the wild carry no standing ambient hazard; check the start tiles against it first.

## Durable state, lifecycle and clocks
None known; the trace decides.

## Problem
Over all worlds hazard deaths on seed 42 fell from 83 to 55 (people 54 to 31), but in highland_traverse only from 18 to 17 (people 13 to 12). They die later, not less: 0 and 1 of 13 people are left at the end of the two seeds.

## Approach
Start with the world's start tiles against ENV-08, then trace.

## Revert Path
Revert the PR.

## Implementation Notes
Investigation 2026-12-25 (rpg-implementer-ubuntu-3). No code changed.

**Cause.** The world's `town_center` is (0, 0), so a body walking "to town" or regrouping heads west from the town (x 170-210) through `mountain_pass_zone` (x 80-120, hazard 2.5). `WorldCompiler.compile()` sets `town_center` only for a region of type "town"; this hometown is type "settlement" (module `settled_quarter`, used by this world only). Other places in the compiler and in `worldassembly/resolver.py` also test "town", so the region gets influence 0 (what else it misses is not traced). The same cause explains TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND.

**Probes** (seed 42, 2400 ticks, real kernel, pinned runner):

| arm | people at start | alive at end | HAZARD deaths | combat deaths | bodies that entered the pass |
|---|---|---|---|---|---|
| main 108685e7c (plus the status-effect fix, which no default world uses) | 13 | 5 | 6 | 2 | 13 |
| control: only `town_center` set to (190, 100) on the built state | 13 | 13 | 0 | 0 | 0 |

Traced HAZARD deaths (body id, tick): 15 (557), 16 (1308), 18 (1444), 9 (1633), 12 (1822), 14 (2334). All six first entered at the east edge holding the target (0, 0), under REGROUP, REACH_LOCATION, RESOLVE_BLOCKER or TOWN_RETURN. None entered for food. Each spent about 500 ticks inside.

**Second finding, a goal choice (not removed by the control, which only keeps bodies out).** Inside a hazard region, REGION_STABILIZATION scores that region and targets its centre with a STABILIZE project (`region_stabilization_scorer.py`), so a body is walked deeper and held there. Bodies 15, 18, 9 and 12 held the target (100, 100). Separately, a body has no knowledge of harmful land: `DangerKind` has only ATTACK and the walk toward a goal reads no hazard (read in the code). TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE is not merged and would not move a wrong town.

**Worlds with no town or settlement region**, so also (0, 0): dungeon_crawl, wilderness_survival, quest_dense_frontier. Whether bodies walk to that corner there was not run; see TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT.

**Not run.** Seed 123 (planner: the check after the fix). No probe of a fix. The daily batch's own count of this world was not re-read.

**Remedy, not decided** (with rpg-planner): (a) content, the region type "town"; (b) code, the compiler treats "settlement" as a town; either way (c) a check that refuses a world whose settlement gives no town centre.

**Where the numbers came from** (ubuntu host, not in the repository): `/data/vboxuser/rpg3-warm-out/pass_probe.py` (args: seed, ticks, out file, and a fourth word for the control), `pass_sum.py`, `pass_42.jsonl`, `pass_42_town.jsonl`.

## Test Summary

## Files Changed

## Completion Summary
