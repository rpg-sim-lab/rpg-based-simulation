---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20270102-TWO-HOSTILE-TOWNSPEOPLE-NEVER-FIGHT-IN-THE-SPECIES-HOSTILITY-TEST
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-TWO-HOSTILE-TOWNSPEOPLE-NEVER-FIGHT-IN-THE-SPECIES-HOSTILITY-TEST

## Title
Two hostile townspeople no longer fight in the species hostility test

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
The slow test `test_species_hostility_increase_does_not_decrease_combat_engagement_rate` is red on main (slow run 53180795449 on a70e81f1a1, found by testing-planner). It passed in run 53080582270 on dc9ac1a1be. It stops at its own check: no fight between a person of the town council and one of the merchant league starts in either variant, over ten seeds of 200 ticks. The hostility between the two still changes as it should.

## Scope
1. Say why no fight starts: the two do not meet, they meet and do something else, or a fight starts and its event is missing. The fight event is made by the event shapers and not by the run observers, so a missing event is the least likely (read, not run).
2. Repair the test's world so that the two meet, or repair the rule if hostile people who meet do not fight although they should.

## Out of Scope
Balance of townspeople's work and fights.

## Acceptance Criteria
- The cause is named with a trace of one seed.
- The test again compares two variants in which the pair fights at least once in the hostile one.

## Related Tickets
- TCK-20261011-SPECIES-HOSTILITY-METAMORPHIC-TEST-USES-A-PAIR-SPECIES-RELATIONS-STILL-GOVERNS

## Related Docs
docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None (hotfix)

## Related Code Areas
The species hostility test of the lab.

## Assumptions / Open Questions
Changes to play in the range that may be the cause: #1524, #1526, #1529, #1537, #1539. The hostile variant may simply lose its chance since townspeople work longer and stand still for it.

## Durable state, lifecycle and clocks
None.

## Problem
The test carries no evidence any more, so a rule that stops hostile people from fighting would not be seen.

## Approach
Trace first, then the smallest repair.

## Revert Path
Revert the PR.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
