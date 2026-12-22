---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-WEIGHS-A-PARTY-WITH-THE-FIRST-EIGHT-BODIES-OF-THE-WORLD-DEAD-OR-UNKNOWN
phase: open
date: 2026-12-22
tags: [adventure, agency, social]
---

# TCK-20261222-A-BODY-WEIGHS-A-PARTY-WITH-THE-FIRST-EIGHT-BODIES-OF-THE-WORLD-DEAD-OR-UNKNOWN

## Title
A body judges forming a party from the first 8 non-monster bodies in the world, whether or not they are alive, near or known to it

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src S; layers 2

## Request Summary
Found while reviewing stage 8a (TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION); rpg-planner asked for this ticket on 2026-12-22. Read at main 55c9314ce.

`AdventureRouteGenerator.generate` (src/domains/adventure/generator.py, the FORM_PARTY branch) has four faults:
1. **Whole world.** The candidates are every body in `state.entities` that is not itself and not role MONSTER. Nothing asks whether the body has met, sees or knows them.
2. **First 8 in state order.** `expected_benefit` and the trust term use `candidates[:8]`: not the nearest or most trusted. The same few bodies decide the benefit for every sociable body, so one job change among them moves everyone's score.
3. **The dead count.** The filter is `getattr(e, "is_alive", True)`. `EntityState` has no `is_alive` (checked by hasattr), so it is always True; life is `e.combat.alive`. Dead bodies stay in the state: in one urban_political run (seed 42, main a166462ad) at tick 1000, 17 of the 30 non-monster bodies in the state were dead, 2 of them (ids 5 and 6) among the first 8 by id.
4. **One nemesis anywhere blocks the route.** The nemesis check runs over every candidate in the world, not over those the body could join.

`src/ai/goals/adventure_scorer.py` (the FORM_PARTY target position) copies the filter, dead bodies included, so the body can be sent to where a dead or never-met body lies.

## Scope
1. Agree the rule first (rpg-planner, with rpg-designer if it needs a new rule): candidates come from what the body perceives, remembers or is bonded to, under KNOW-01, KNOW-02 and AGENCY-05. State what happens when it knows nobody.
2. One shared candidate function, used by the generator and by the target position, in place of the two copies.
3. Life is read from `combat.alive`.
4. The nemesis block looks only at those candidates.
5. Any limit on their number has a stated order (for example trust, then distance, then id), so it is deterministic.

## Out of Scope
- The scorer's formula and weights (docs/mechanics/04_strategic_cognition.md 7.1 to 7.3).
- How groups form and end (src/systems/world_systems/groups.py).
- Which role an occupation maps to.

## Acceptance Criteria
- A dead body is never a candidate and never the target; a test with one living and one dead candidate shows it.
- A body the subject has never met or perceived changes neither the benefit nor the block; a test adds one far away and the route stays equal.
- A known nemesis still blocks; an unknown or distant one does not.
- A kernel scenario shows a body choosing FORM_PARTY toward a living ally it knows, with a control.
- Bible 04 section 7.2, which documents `candidates[:8]`, and the parity entry are updated, with a divergence entry.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION: makes the scorer's input label correct; does not touch this.
- TCK-20260811-RELATIONSHIP-AWARE-FORM-PARTY: added the trust term.

## Related Docs
- docs/world_rules/knowledge-agency/knowledge-information.md (KNOW-01, KNOW-02), docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-05)
- docs/mechanics/04_strategic_cognition.md section 7.2

## Related Stored Artifacts
- none

## Related Code Areas
- src/domains/adventure/generator.py, src/ai/goals/adventure_scorer.py, src/systems/social_systems/party_composition.py
- tests/unit/domains/adventure/, tests/unit/strategic/test_adventure_route_materialization.py

## Assumptions / Open Questions
- Not measured: how often FORM_PARTY wins, and how often a dead or unknown body changed that choice. Measure this first.
- This changes goal scoring, so it needs the long-run evidence in force when it is planned.
- KNOW-05 is about places, not people; whether people need their own rule is a question for step 1.

## Durable state, lifecycle and clocks
None new. It reads existing bonds, perception and memory; no record is added unless step 1 decides so.

## Problem
Sociable bodies weigh a party with strangers and corpses: a choice from facts they cannot have, and an alive check that never does anything.

## Approach
Settle which bodies a subject may consider, then use one candidate function in both places, with the real alive flag.

## Revert Path
Revert the PR; no state shape changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
