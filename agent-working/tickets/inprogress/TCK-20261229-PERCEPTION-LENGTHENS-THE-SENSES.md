---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES

## Title
Perception lengthens the senses and takes points

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 1-20; layers 2

## Request Summary
Owner: the nine attributes version 2, #1093 8171585807. A body sees, hears and smells 1% farther for each point of perception above 5, at most a quarter farther, so perception has a use and opens to points.

## Scope
1. The one gate of the senses divides the distance by the body's factor before the fall-off; touch is left out.
2. The factor is a row of the attribute uses table. At night a person sees another at 6.5 tiles at 5, 7.2 at 15, 8.1 at most.
3. Leads kept: one more at 25 in place of one more per three points.
4. Perception joins the open attributes, with its reason as data.

## Out of Scope
The ten-tile limit of the search, which stays; stealth; new senses.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: at the same distance at night the keen body notices and acts on an enemy that its twin does not; at 5 nothing changes.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE and TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (first)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md; docs/world_rules/knowledge-agency/perception.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES/

## Related Code Areas
src/world/perception/gate.py; src/strategy/cognition_capacity.py

## Assumptions / Open Questions
None open. Rulings by rpg-designer, 2026-12-31: a body at 5 or below senses as today; the 12 points of a level start from strength 3, vitality 3, endurance 2, agility 2, perception 2; bravery pushes perception by -0.2, fights, flights and wounds do not.

## Durable state, lifecycle and clocks
None new.

## Problem
Perception changes almost nothing a body can do.

## Approach
One factor in the one gate, for every body alike.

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
