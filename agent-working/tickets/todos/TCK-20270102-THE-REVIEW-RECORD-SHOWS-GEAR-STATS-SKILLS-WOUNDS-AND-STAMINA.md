---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA

## Title
The review record of a run shows each body's gear, stats, attributes, skills, wounds and stamina

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 5; src small; layers 1

## Request Summary
From hud-designer (rpg-private#2 8302991044): the viewer's panel for one creature needs facts that the record does not hold. Agreed with rpg-planner on 2027-01-02.

## Scope
Six facts of a body, each written only when it changes:
1. worn gear per slot, carried items with their number;
2. attack, defence, evasion, speed and reach;
3. the nine attributes;
4. learned skills (ids);
5. wounds and states such as injured: a wound has a kind and how far it has healed, a healed wound leaves the list, scars stay;
6. stamina in coarse steps.

## Out of Scope
Readiness, hunger, sleep debt and the running action (TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION). The viewer. New events, scores or weights.

## Acceptance Criteria
- Real kernel, default flags, two kinds of body: each of the six facts shows a change at the tick it happens. Control: a tick without a change adds nothing.
- Attack, defence, speed and reach equal what the game itself uses for that body at that tick.
- The state hashes of a run are equal with the recorder on and off.
- The size of one day's record before and after is measured and written in the PR.
- Older records without these facts still load.

## Related Tickets
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (first)
- TCK-20270102-WOUNDS-HEAL-IN-KINDS (first)

## Related Docs
- docs/observability/review_record.md

## Related Stored Artifacts
None.

## Related Code Areas
The review record, its writer and its reader in src/observability.

## Assumptions / Open Questions
- Starts when both tickets above are on main. Whoever is free builds it.
- A trial outside the repository (frontier_living_world, seed 45, 7,200 ticks, f988ec2a3) gave 6.3 MB, 0.7 MB compressed, with readiness written on every tick it changed. Equal hashes were not checked there.

## Durable state, lifecycle and clocks
N/A: a recorder that only reads; nothing new is saved in the world.

## Problem
A creature's panel in the viewer can show a name and health, but not what the creature wears, can do or suffers from.

## Approach
One shared part (rpg-private#2 8303224790): a fact is one entry in one list (its name, how it is read from the body, how coarse), and the writer does "only on change" once for all. The ticket about needs and the running action builds that list; this one only adds entries. Values the game works out are read through the game's own functions, never worked out again in the recorder.

## Revert Path
Revert the commit; older and newer records both load without the entries.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
