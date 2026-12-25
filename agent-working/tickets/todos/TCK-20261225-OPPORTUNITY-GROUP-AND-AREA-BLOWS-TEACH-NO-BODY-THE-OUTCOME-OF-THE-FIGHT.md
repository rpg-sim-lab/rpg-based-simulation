---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-OPPORTUNITY-GROUP-AND-AREA-BLOWS-TEACH-NO-BODY-THE-OUTCOME-OF-THE-FIGHT
phase: open
date: 2026-12-25
tags: [combat]
---

# TCK-20261225-OPPORTUNITY-GROUP-AND-AREA-BLOWS-TEACH-NO-BODY-THE-OUTCOME-OF-THE-FIGHT

## Title
Opportunity, group and area blows teach no body the outcome of the fight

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
files 6; src small; layers 1

## Request Summary
Only a single-target attack or skill runs fight learning. A kill by an opportunity blow, a group hit or an area attack (its primary target and its splash victims) teaches neither body anything (source read).

## Scope
The three resolve their own CombatUpdates outside `with_fight_learning`: opportunity and group blows in movement's resolution, area attacks in the AOE action. Decide what each victim and attacker should learn, and run the same learning for them from that one function.

## Out of Scope
How an outcome is classified; a surviving exchange still teaches nothing.

## Acceptance Criteria
1. Each of the three either teaches as a plain attack's kill does, or the ticket records why it should not.
2. One real-kernel scenario with default flags, two kinds of body, and a control.

## Related Tickets
- TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT

## Related Docs
docs/mechanics/04_strategic_cognition.md section 13.5a

## Related Stored Artifacts
None.

## Related Code Areas
src/engine/movement.py; src/engine/domain/aoe_actions.py; src/domains/combat_engagement/learning_outcome.py

## Assumptions / Open Questions
A group kill: whether every attacker learns, or only the first.

## Durable state, lifecycle and clocks
No new field; more writes to the existing opponent memory.

## Problem
A body can win or lose a fight and remember nothing of it.

## Approach
Route the three through the shared function.

## Revert Path
Revert the PR.

## Implementation Notes


## Test Summary


## Files Changed


## Completion Summary

