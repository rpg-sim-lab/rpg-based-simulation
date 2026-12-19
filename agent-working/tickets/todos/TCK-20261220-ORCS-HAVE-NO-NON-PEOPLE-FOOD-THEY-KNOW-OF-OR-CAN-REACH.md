---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH
phase: open
date: 2026-12-20
tags: []
---

# TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH

## Title
Orcs have no non-people food they know of or can reach

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src 0-50; layers 1

## Request Summary
Found by the people-taboo behaviour kit v5 (q112, head bdc2fe840 against base ca6a3f470, console /mnt/data2/rpg-measure/lib/host_runs/q112/console.log, section 4). Drafted by rpg-implementer-2 and filed by rpg-planner.

At t0 every orc body in crowded_frontier (seeds 42, 123 and 456) has 2 edible nodes, both unknown to it and 79-129 tiles away (Manhattan). It has no non-people prey, no known food place and nothing carried. At base the orcs lived on people carcasses. Owner #1093 7859255892 point 2 ("People must not eat other people") removes that food. At head on seed 42, orcs 34, 35 and 37 died (COMBAT, hunger 100) having taken no non-people food, and the orc kind died out. Orcs that survived on the other seeds lived on carried berries.

The orc extinction is a STOP that goes to the owner via the lead. This ticket is the "orc food supply" option in that ask. Do not start it before the owner's answer.

## Scope
Give orcs in the gate worlds a non-people food source they can know of or find. This is a data change (world or content files), not a taboo change.

## Out of Scope
The people taboo and food_taboos data. Orc diet rules beyond adding a reachable source. Other kinds' extinctions (TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN).

## Acceptance Criteria
1. In crowded_frontier, each orc body has at least one non-people food source that it knows at t0, or can find by its own search before the starving line.
2. On seeds 42, 123 and 456 at 7200 ticks, no orc extinction is attributable to hunger. The report gives, per orc, the non-people food it took before death.
3. Food amounts and distances live in data files (#715 6997644382).
4. food_taboos is unchanged.
5. The people taboo is unchanged, and so is any culture's declared taboo list.

## Related Tickets
TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE; TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN.

## Related Docs
docs/mechanics/03_economic_laws.md; docs/world_rules/life-body/survival-needs.md.

## Related Stored Artifacts
None yet. Evidence: /mnt/data2/rpg-measure/people-taboo/out_v5.

## Related Code Areas
World and content data for crowded_frontier (resource nodes, orc home region). Code only if the search cannot find a placed node.

## Assumptions / Open Questions
The owner's answer to the orc-extinction STOP decides whether this ticket runs. Whether the fix is a placed node, a known food place or prey is for the plan and rpg-designer.

## Durable state, lifecycle and clocks
None expected (data only).

## Problem
Once people are not food, orcs starve: nothing else they can eat is known to them or near them.

## Approach
Read the crowded_frontier world data for the orc home region. Add or move a non-people food source within reach in data. Re-measure seeds 42, 123 and 456 at 7200 ticks.

## Revert Path
Revert the data change.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
