---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-HARVEST-AND-CRAFT-EVENTS-SAY-WHAT-AND-HOW-MANY
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-THE-HARVEST-AND-CRAFT-EVENTS-SAY-WHAT-AND-HOW-MANY

## Title
The events of harvesting and crafting say which item and how many pieces

## Status
OPEN

## Tier
hotfix

## Type
feature

## Priority
P3

## Request Summary
The daily world report shall show what is harvested, crafted and found (rpg-private#2 8298051562). The event `resource_harvested` names only the node and `item_crafted` only the source (read at b763609848, nothing was run), so nobody can count materials or items from them.

## Scope
1. Both events also carry the item and the number of pieces that the body really received, as the applied transfer had them: one pair per item, in a fixed order.
2. Shop deals and things picked up, gear included, carry item and number too.
3. The numbers survive in what an online run uploads. Today an upload keeps only how often an event happened, and the loot rows of the cause record list only food taken from corpses (testing-planner's finding on batch 53211483095). Agree the place and shape with testing-planner before building: a small total per kind of creature, item and way (harvested, crafted, picked up, bought), not one row per event.
4. The event ledger and the stored sample of the event extractor follow.

## Out of Scope
The table in the daily report (testing-planner builds it from these events). New events, scores or weights. The squares a body has walked through.

## Acceptance Criteria
- Real kernel, default flags: a body harvests and another crafts; each event names the item and the number that arrived in the bag, also when the bag was too full for all of it. Control: a body that receives nothing gives no event with a number.
- Two kinds of body.
- The scores of simulation quality do not move: the scorers read no new field.

## Related Tickets
- TCK-20270102-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-HARVEST-CRAFT-FIND-AND-BUY (testing-planner; waits for this one)

## Related Docs
- docs/event_ledger/

## Related Stored Artifacts
None.

## Related Code Areas
the economy events of observability, their extractor and shaper

## Assumptions / Open Questions
- Rides with the delivery in which trading and the work at the hall take time; no delivery of its own.
