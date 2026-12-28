---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-ADVENTURE-PLANNER-STARTS-TRIPS-IT-CANNOT-FINISH
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-THE-ADVENTURE-PLANNER-STARTS-TRIPS-IT-CANNOT-FINISH

## Title
The adventure planner starts trips it cannot finish

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 5; src S; layers 1

## Request Summary
The planner offers buying gear, crafting and asking for services. They can win a choice, but their target is a service name without a place, so no walk starts; crafting is offered for recipes the body does not know and then refused. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. No option is offered whose act has no place to go or cannot be carried out by this body: buy upgrade, craft upgrade, recover by a service.
2. Give up the family, not the case: the ways that replace them are goals of their own. State in the plan which of the 16 families stay (gather, ask information if it can act) and which are removed from the generator; a removed family's dead scoring goes with it.
3. Form a party is the partner ticket's; leave it.

RULED by rpg-planner, 2026-12-26: no pull request of its own. rpg-implementer-2 counted it in an existing record (goal baseline q664, 2 worlds, seed 42, 7,200 ticks, before #1407): the planner wins 61 of 16,784 choices (0.4%), and no buying, crafting or asking project was seen. So it is not a part of the time bodies are stuck.
4. Each family leaves the generator in the pull request that brings its replacement: buy upgrade with buying gear, craft upgrade with crafting for sale, ask information with telling a place, the inn and repair offers with whichever of these comes first. The nine families that are never generated, and the service offers nobody reads, go with the last one. This ticket closes then.

Read on f68c6e3eb, nothing run:

| Family (16) | Call | Evidence |
|---|---|---|
| gather_resource | keep | target is a node id: walk, then HARVEST (tactical_objective; test_harvest_to_event) |
| recover (forced, low_health/healing) | keep | adventure_scorer gives a known bed or own tile |
| recover (rest_inn, repair_gear offers) | remove | target "opp_rest_inn"/"opp_repair_gear", no position: REACH_SERVICE -> MOVE_TO None |
| buy_upgrade | remove | target "opp_buy_small_potion", no walk; ShopService works only if already within 2 tiles of a shop |
| craft_upgrade | remove | offered for every recipe (no recipe_known check), refused; BUT a known recipe with materials crafts anywhere (see U1) |
| ask_information (offer) | remove | adapter NO_OP (no query_kind); no service in services.yaml yields "ask_info", so never offered |
| ask_information (forced) | remove | walks to town_center, then the same NO_OP |
| form_party | leave | partner ticket TCK-20261222-A-BODY-WEIGHS-A-PARTY-... |
| defer_with_reason | keep | utility 0 fallback |
| train_skill, take_easy_quest, hunt_weak_enemy, sell_loot_for_gold, scout_location, return_town, quest_opportunity, protect_target, own_survival | already never generated | only AdventureRouteOption constructors in src are generator.py and service.py (defer) |

## Out of Scope
Repairing the planner so that it carries these trips: the new goals do that.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body for which one of these won before does something else now; the control on the old rule stands still.
- [ ] No family is generated without an executable act: a test over all generated families.
- [ ] The share of time without progress before and after, from the daily report.

## Related Tickets
- TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/domains/adventure/

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
The planner offers buying gear, crafting and asking for services. They can win a choice, but their target is a service name without a place, so no walk starts; crafting is offered for recipes the body does not know and then refused.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
