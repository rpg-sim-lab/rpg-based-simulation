---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY

## Title
The fight goal picks a near beast that is no enemy

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src small; layers 1

## Request Summary
The fight goal offers a wild creature within five tiles because the catalogue calls it a contextual threat to the body's people. The tactical layer and the attack law never use a faction verdict for a wild creature (decision 47). So a townsman may hold a goal to fight a beast he has no reason against, and strikes it once anything makes the blow legal: the beast was hit by him lately, holds a report of his blow, or hunts him.

## Scope
- The goal offers a wild creature only for a reason the relation gives (prey, attacker of the body's side, a recent hit), like the tactical layer does.
- Decided (rpg-designer, 2026-12-29): a wild creature that is near and has done nothing is no reason to fight, the same rule for every kind. The reasons are the ones the relation already gives: prey, attacker of the body's side seen or reported, a recent hit, a beast that hunts the body. Nothing new is added.
- Only the fight goal changes. Noticing the danger, keeping away, fleeing and warning stay, and a hunter may still go for the beast as prey.
- Left for own land, no ticket yet: "a dangerous beast close to what I guard" as the reason of a body that guards a place, for every kind, a wolf's den included. It does not belong to the default enemies per kind.

## Out of Scope
Fights between peoples; the noticing of dangers (keep-away, saliency); help values.

## Acceptance Criteria
1. Real-kernel scene, at least two kinds of townsman and a slime: with no report and no hit, no fight goal and no blow; with a report, the fight.
2. A body that saw the beast attack a neighbour is never less willing to fight it than one that saw nothing.
3. The pinned faction-verdict list loses a row or a count, or the ticket says why not.

## Related Tickets
TCK-20261226-OWN-SIDE-AS-THE-ONLY-REASON-TO-FIGHT-IS-SCALED-BY-THE-HELP-VALUE; TCK-20261222-GOAL-SCORING-COUNTS-A-CONTEXTUAL-ENEMY-AS-HOSTILE-BEFORE-ANY-FIGHT

## Related Docs
docs/mechanics/04_strategic_cognition.md ("Whom a body goes to fight"); divergences 2.293 and 2.327

## Related Stored Artifacts
plan, investigation and test plan of this ticket

## Related Code Areas
The combat-engage scorer; the relation and the attack law.

## Assumptions / Open Questions
Seen in check q1028: in the scene of an attacker that comes back, a guard with no report left still struck the slime again, first at tick 357. The path was then read from the code (inspected, not traced). Whether a town should face a beast that only comes near is a design question for rpg-designer.

## Durable state, lifecycle and clocks
None new expected.

## Problem
A villager with a low help value who saw a wolf bite a neighbour is less keen to fight it than one who saw nothing, because the first has a weighed reason and the second an unweighed one.

## Approach
Settle the design question, then let the goal ask the relation for wild creatures.

## Revert Path
Revert the PR.

## Implementation Notes
- None yet.

## Test Summary
- None yet.

## Files Changed
- None yet.

## Completion Summary
- Open.
