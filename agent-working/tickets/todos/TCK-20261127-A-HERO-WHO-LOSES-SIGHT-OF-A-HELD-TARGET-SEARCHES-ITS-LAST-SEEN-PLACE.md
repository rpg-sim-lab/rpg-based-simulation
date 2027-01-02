---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261127-A-HERO-WHO-LOSES-SIGHT-OF-A-HELD-TARGET-SEARCHES-ITS-LAST-SEEN-PLACE
phase: open
date: 2026-11-27
tags: [cognition]
---

# TCK-20261127-A-HERO-WHO-LOSES-SIGHT-OF-A-HELD-TARGET-SEARCHES-ITS-LAST-SEEN-PLACE

## Title
A hero who loses sight of a held target goes to search its last-seen place before giving up.

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-27, deferred to the cognition plan (owner #715 7187036170), from rpg-designer's PERC-02b PH ruling. After PERC-02b, a held target that leaves perception ends the objective FAILED/ABANDONED in that evaluation, matching the chase's _held_target_in_view rule. The navigation target already holds the last-perceived tile. A searching step before giving up is the natural next behaviour.

## Scope
- On loss of perception, the objective goes to its last-perceived tile (typed state, already present) for a bounded search, then ends if the target isn't re-perceived.

## Out of Scope
- Any change during M1.

## Acceptance Criteria
- The designer's own-job read; no omniscient reads (the PH bars from PERC-02b still hold).

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
- overlap scan: none known.

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- None.

## Related Code Areas
- the held-target objective (entity_target_outcome, pursue_objective)

## Assumptions / Open Questions
- How long the search lasts, and whether it's in data (sim settings belong in data/).

## Durable state, lifecycle and clocks
- None new unless stated in Scope.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Still so: `entity_target_objective.py` ends the goal when its target is not perceived. For a hunt the delivery of TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH adds the place where prey was last seen; for a fight nothing exists.
