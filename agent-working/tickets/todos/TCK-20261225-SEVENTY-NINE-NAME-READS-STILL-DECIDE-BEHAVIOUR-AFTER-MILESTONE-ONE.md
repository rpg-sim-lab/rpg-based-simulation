---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261225-SEVENTY-NINE-NAME-READS-STILL-DECIDE-BEHAVIOUR-AFTER-MILESTONE-ONE
phase: open
date: 2026-12-25
tags: [architecture]
---

# TCK-20261225-SEVENTY-NINE-NAME-READS-STILL-DECIDE-BEHAVIOUR-AFTER-MILESTONE-ONE

## Title
79 reads of a role, kind or faction name still decide behaviour after Milestone 1

## Status
EPIC_SCOPED

## Tier
epic

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files many; src L; layers 4

## Request Summary
Milestone 1 may close with these reads disclosed as not met (owner, #1093 8061810744). They must not be lost in the item 6 ticket, so they get this list. A kind, role or faction name must not decide what a body does; a declared property does.

## Scope
One child ticket and one PR per group, each naming the property that takes the name's place. Counts as listed in the Milestone 1 disclosure (read there at 62c5c1511).
1. Who joins a party, and in which role (16); tactics, partner fit and candidate buckets, by tactical role name (9).
2. Which faction a spawned monster kind gets (11).
3. Faction side, hostility and alignment, from parts of a faction id (12); how threatening a region is (3).
4. The legacy role from parts of a role id (9). Goes last: other groups read it.
5. Who has a person's needs (5); who may take work as a newborn (1); which vacancies count as production (2); who guards (1).
6. A body with no identity, or a territory, by the MONSTER role (3); territory maturity (2); world boss and dragon lair (4); evolution by the hero role (1).

## Out of Scope
Harmless names (deferred by the owner). Monster-pair hostility (TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS).

## Acceptance Criteria
- The name-switch allow-list has no row of these groups left.
- Each group's PR has one real-kernel scenario with two or more kinds and a control; a kind declared only in content gets the behaviour by its property.

## Related Tickets
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE

## Related Docs
docs/plans/systemic_world/m1_disclosure.md (rows D2.1 to D2.14, on #1381)

## Related Stored Artifacts
None yet.

## Related Code Areas
The rows of the name-switch allow-list.

## Assumptions / Open Questions
Group 1 comes after scored brain PR 2, which edits tactics. Rows may fall away by other work; count again before each child.

## Durable state, lifecycle and clocks
None.

## Problem
A new kind declared in data still behaves by names in code in these places.

## Approach
By group, as listed.

## Revert Path
Per child PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
