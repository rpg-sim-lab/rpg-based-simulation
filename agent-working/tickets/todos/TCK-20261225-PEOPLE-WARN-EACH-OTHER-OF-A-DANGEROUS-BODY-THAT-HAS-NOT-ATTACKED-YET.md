---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-PEOPLE-WARN-EACH-OTHER-OF-A-DANGEROUS-BODY-THAT-HAS-NOT-ATTACKED-YET
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-PEOPLE-WARN-EACH-OTHER-OF-A-DANGEROUS-BODY-THAT-HAS-NOT-ATTACKED-YET

## Title
People warn each other of a dangerous body that has not attacked yet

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
files 6; src 50-200; layers 2

## Request Summary
A danger report starts only when somebody is attacked. A townsperson who sees a foe it judges too strong to fight, standing idle near the town, can only keep away; nobody else learns of it until the first victim. rpg-designer asked for this ticket on 2026-12-25 and owns its design.

## Scope
- Design first (rpg-designer): what a body may report about a danger it has only seen, who hears it, how sure they are of it, and what they then do.
- One rule for every kind that can report, weighed with the other needs, with no special case for towns or goblins.

## Out of Scope
- Town defence step B, which comes first.
- Reports of an attack; they exist.

## Acceptance Criteria
- [ ] An approved design with its design-fit reply.
- [ ] A real-kernel scenario with at least two kinds and a control, ending in what the warned bodies did.

## Related Tickets
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/knowledge-agency/knowledge-information.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/danger_reports.py

## Assumptions / Open Questions
- A warning about a harmless passer-by must not empty a town: how a report without an attack fades is part of the design.

## Durable state, lifecycle and clocks
To be set at design. A seen-danger report would be a durable record with an end of its own.

## Problem
Knowledge of a danger stays with the one who saw it, until somebody is hurt.

## Approach
Design after town defence step B has been seen working.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
