---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-PARTY-FOLLOWER-IS-DRAWN-TO-ITS-LEADERS-FINISHED-OBJECTIVE
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-PARTY-FOLLOWER-IS-DRAWN-TO-ITS-LEADERS-FINISHED-OBJECTIVE

## Title
A party follower is drawn to its leader's finished objective

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src under 20 lines; layers 1

## Request Summary
Independent review note 3 on #1276 (rpg-planner, 2026-12-24): a reader of an objective's direction was missed by TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT. Read, not executed; the defect predates that change.

## Scope
`PartyCoordinationSystem.apply_leadership_influence` (`src/systems/social_systems/party.py`) reads `gives_direction` before it turns the leader's active objective into a follower's goal. Check the directive propagation in `src/systems/world_systems/groups.py` for the same read.
2. The source of a RECRUITMENT contract holds that contract too, and `apply_leadership_influence` does not check that the subject is the contract's member: it takes the subject as its own leader and adds its own live objective as a candidate (boost 25 or more). Added 2026-12-25 (rpg-planner), found while tracing TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS.

## Out of Scope
Any other change to party influence or its weights.

## Acceptance Criteria
1. A follower of a leader whose active objective is RESOLVED or FAILED gets no party goal from it; with an ACTIVE objective it does (control).
2. The source of a contract gets no party goal from its own objective; the contract's member still does (control).

## Related Tickets
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT

## Related Docs
- docs/mechanics/04_strategic_cognition.md section 1 (Limits)
- docs/mechanics/07_social_political_dynamics.md (Leadership Influence)

## Related Stored Artifacts
None.

## Related Code Areas
- src/systems/social_systems/party.py

## Assumptions / Open Questions
Whether a party follower reaches this path in any measured world is not known.

## Durable state, lifecycle and clocks
None: a read of an existing typed field.

## Problem
A follower's goal copies the leader's objective without reading its status.

## Approach
Skip a finished objective with the existing predicate.

## Revert Path
Revert the commit.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
