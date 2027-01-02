---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-FLEEING-ONE-HOSTILE-DOES-NOT-COUNT-A-STILL-ONE-WHEN-CHOOSING-ITS-DIRECTION
phase: open
date: 2026-11-30
tags: [cognition]
---

# TCK-20261130-A-BODY-FLEEING-ONE-HOSTILE-DOES-NOT-COUNT-A-STILL-ONE-WHEN-CHOOSING-ITS-DIRECTION

## Title
While fleeing one predator, a body doesn't count a still one in range when it chooses its direction, so it may flee toward the still one

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30. Post-M1, HELD for the cognition plan, not a blocker (rpg-designer, drafts/rpg-designer-fc1-extractor-pin-read.md 9d6ebf11; INSPECTED). Found while reading FC-1's moved fixture (TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-...).

`avoid_what_can_eat_me` flees away from the THREATENING set only; WARY is read only when nothing is THREATENING. With closing bounded to 10 ticks (divergence 2.253), a body with a recent THREATENING eater and a still, lapsed one in range flees away from the first alone. Main hid it by calling the still one THREATENING for as long as neither moved. Whether body 43 of lifecycle_full_coverage_world:42 at tick 107 stepped toward the still one wasn't recorded.

Overlap scan: search_docs (flee direction, retreat destination, wary) and the todos found the retreat-motion tickets (TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT, TCK-20261021-TWO-SUBJECTS-HOLD-A-MUTUAL-THREATENING-FLEE-STANDOFF) as neighbours, none naming this.

## Scope
1. Show it (executed): a scene with one recent THREATENING eater and one still eater in range; record the flight direction and whether it's toward the still one.
2. Design with the cognition plan: the designer's natural fix is to pass THREATENING plus the WARY ones within WARY_DISTANCE to retreat_destination.
3. Tests for the scene and the controls.

## Out of Scope
- FC-1's recency rule (its own ticket).
- A wake or a new AGENCY rule.

## Acceptance Criteria
- The scene is shown or the ticket closes NOT REPRODUCING; a fix, if ruled, with tests and docs.

## Related Tickets
- TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP, TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT

## Related Docs
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md 2.253

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-fc1-extractor-pin-read.md (9d6ebf11)

## Related Code Areas
- src/engine/tactical_avoid.py, src/engine/tactical_destinations.py (retreat_destination)

## Assumptions / Open Questions
- HELD until the cognition plan.

## Durable state, lifecycle and clocks
- No new state.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Closes With
Closes with TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, with scored brain PR 2, approved #1093 8067514804.

**Checked 2026-12-26 on main 19770e06f (rpg-planner): stays open.** The old avoid step is gone; by reading, the scored brain counts a still foe only when it is near. The scene with two eaters has not been run. The criterion is unchanged.

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Narrower: a flight counts every threat except one that is only in view. Left: a still body of equal strength within 4 tiles that could eat me reads as only in view (`danger_reading.py:161-164`).
