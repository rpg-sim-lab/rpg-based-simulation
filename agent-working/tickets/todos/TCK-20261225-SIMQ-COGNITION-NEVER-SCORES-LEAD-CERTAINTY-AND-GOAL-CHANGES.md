---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-SIMQ-COGNITION-NEVER-SCORES-LEAD-CERTAINTY-AND-GOAL-CHANGES
phase: open
date: 2026-12-25
tags: [simulation-quality, cognition, observability]
---

# TCK-20261225-SIMQ-COGNITION-NEVER-SCORES-LEAD-CERTAINTY-AND-GOAL-CHANGES

## Title
SimQ: the COGNITION scorer never scores a lead certainty change or a goal change, because the events lack the fields it reads

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 5; src 1-150; layers 2

## Request Summary
Found by testing-planner on 2026-12-25 by reading main 108685e7c; rpg-planner checked the scorer and both producers by reading. Not run.

## Scope
1. `lead_certainty_changed`: the scorer reads `certainty_delta` and `lead_active`. Both producers send only the lead id and the two certainty names, so the delta is always 0 and the event is always dropped (`knowledge_sharpening` and `knowledge_rot` never fire from it). The sibling event `lead_certainty_updated`, which INFORMATION reads, carries both fields. Send them on both events, from one shared helper.
2. `strategic_goal_changed`: the scorer rewards `reason == "rescoring"`. No code under src/ sets that reason, so `cognition_replan` never fires. The goal-lock branch counts only tags that this same rule makes, so `goal_lock_no_cognition` cannot fire either. Decide what the rule should read (which events mean "the body chose again for its own reasons"), or retire both rules with their weights.
3. `StrategicConcernRaised` is also translated to `strategic_goal_changed`. Decide whether a raised concern is a goal change for this scorer.

## Out of Scope
The number of events needed for a grade (TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED).

## Acceptance Criteria
1. A lead certainty change made by a real producer scores in COGNITION: up gives `knowledge_sharpening`, down on an active lead gives `knowledge_rot`.
2. Every COGNITION rule that stays can fire from an event a real producer makes, and a test proves it without fields added by hand.
3. docs/simulation_quality/ says what each rule reads.

## Related Tickets
- TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED
- TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN

## Related Docs
docs/simulation_quality/quality_scoring_contract.md; docs/simulation_quality/event_type_coverage.md

## Related Stored Artifacts
None.

## Related Code Areas
src/simulation_quality/scorers/cognition.py; src/simulation_quality/quality_hub.py; src/observability/event_shapers.py; src/observability/extraction/leads.py

## Assumptions / Open Questions
- The fix moves COGNITION scores, so it lands with the milestone re-pin (owner #1093 8052270520); do not start it before.
- The scored brain replaces how goals are chosen; take its decision event into account for scope item 2.

## Durable state, lifecycle and clocks
None.

## Problem
Four COGNITION rules look active and never fire. The unit tests pass because they add the missing fields by hand.

## Approach
Give the producers the fields, then prove each rule from a real event.

## Revert Path
Revert the PR; the scores return to today's.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
