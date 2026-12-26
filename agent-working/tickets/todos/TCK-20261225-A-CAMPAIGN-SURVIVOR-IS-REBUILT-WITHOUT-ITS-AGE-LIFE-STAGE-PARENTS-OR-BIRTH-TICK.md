---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261225-A-CAMPAIGN-SURVIVOR-IS-REBUILT-WITHOUT-ITS-AGE-LIFE-STAGE-PARENTS-OR-BIRTH-TICK
phase: open
date: 2026-12-25
tags: [lifecycle]
---

# TCK-20261225-A-CAMPAIGN-SURVIVOR-IS-REBUILT-WITHOUT-ITS-AGE-LIFE-STAGE-PARENTS-OR-BIRTH-TICK

## Title
A campaign survivor is rebuilt without its age, life stage, parents or birth tick.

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
files 4; src small; layers 1

## Request Summary
Found while planning life stages per species (rpg-planner approved filing it). `src/domains/campaigns/survivor_rebuild.py` builds the survivor afresh for the next episode, so age, life stage, parents and birth tick start over.

## Scope
- Carry age, life stage, parents and birth tick across episodes, or record why one of them is not carried.

## Out of Scope
- The life-stage values and draws.

## Acceptance Criteria
- A survivor that was old in one episode is old in the next, with a control.

## Related Tickets
- TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES
- TCK-20260911-CAMPAIGN-SURVIVOR-IDENTITY-NOT-RESTORED-ON-RECONSTRUCTION (left life stage out on purpose: no real spawn set it then)

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/domains/campaigns/survivor_rebuild.py

## Assumptions / Open Questions
- Whether time passes between episodes is not decided here.

## Durable state, lifecycle and clocks
- The survivor record gains the carried fields.

## Problem
A survivor's age starts over in each episode.

## Approach
Carry the four fields through the survivor record.

## Revert Path
Revert the PR.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
