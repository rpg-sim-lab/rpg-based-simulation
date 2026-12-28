---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CAMPAIGN-SURVIVOR-WEARS-GEAR-IT-DOES-NOT-CARRY-AND-LOSES-ITS-OWN-REACH
phase: open
date: 2026-12-26
tags: [lifecycle]
---

# TCK-20261226-A-CAMPAIGN-SURVIVOR-WEARS-GEAR-IT-DOES-NOT-CARRY-AND-LOSES-ITS-OWN-REACH

## Title

A campaign survivor wears gear it does not carry, and loses its own reach and base values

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

files 4; src S; layers 1

## Request Summary

Found by the fresh review of PR #1423 (comment 8088336390) and stated as a limit in PR #1421. The rebuild of a survivor for the next campaign episode carries the worn slots and their durability but not the bag, and does not carry the values recorded at spawn.

## Scope

- Carry the bag (and purse, if it is not carried) from episode to episode, so that a worn item is also a carried item.
- Carry the own reach and the other values recorded at spawn, so that an archer survivor shoots again.
- An old carry-forward record without these fields still loads: no bag means the slots without an owned item are cleared.

## Out of Scope

Age, life stage, parents and birth tick (the ticket below); common knowledge of survivors; wounds and scars (left behind on purpose).

## Acceptance Criteria

- [ ] A survivor that wore a sword has it in the bag in the next episode, and can take it off or replace it.
- [ ] A survivor whose slot names an item it does not own wears nothing there and gets no bonus.
- [ ] A survivor archer has its own reach in the next episode; a melee body keeps 1.
- [ ] An old record loads.

## Related Tickets

- TCK-20261225-A-CAMPAIGN-SURVIVOR-IS-REBUILT-WITHOUT-ITS-AGE-LIFE-STAGE-PARENTS-OR-BIRTH-TICK (same function; do both in one PR)
- TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES
- TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH

## Related Docs

docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts

None.

## Related Code Areas

`src/domains/campaigns/survivor_rebuild.py`, the carry-forward record in `src/domains/campaigns/`

## Assumptions / Open Questions

Read from source on 2026-12-26, not run. Only campaign episodes are touched; the daily worlds are not.

## Durable state, lifecycle and clocks

Adds fields to the carry-forward record: written when an episode ends, read once when the next one starts.

## Problem

Since bodies put on better gear by themselves, more survivors wear something. Such a survivor keeps the bonus of an item it does not have, and the slot never clears.

## Approach

Extend the carry-forward record and its one writer and one reader.

## Revert Path

Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
