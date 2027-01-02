---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-CHECK-THAT-A-MEETING-WAKES-THE-BRAIN-STAGES-ITS-OWN-MEETING
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-THE-CHECK-THAT-A-MEETING-WAKES-THE-BRAIN-STAGES-ITS-OWN-MEETING

## Title
The check that a meeting of enemies wakes the brain stages its own meeting

## Status
OPEN

## Tier
hotfix

## Type
test

## Priority
P3

## Request Summary
`test_decision32_notice_and_decide` runs a whole world and needs enemies who happen to stand beside each other for two ticks. A change of behaviour has emptied it twice. Finding of lead-planner-u24, 2027-01-02.

## Scope
A small staged scene with two hostile bodies that come to stand beside each other, two kinds, and a control in which the wake is switched off and the episode ends without a decision. The whole-world run goes once the scene asks the same.

## Out of Scope
The wake rule itself.

## Acceptance Criteria
- The scene is red without the wake and green with it, for two kinds.
- No check on creature meetings depends on a pinned world and seed any more.

## Related Tickets
- TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
the scheduler's wake beside an enemy

## Assumptions / Open Questions
None.

## Implementation Notes
Goes with the next batch that touches these scenes.
