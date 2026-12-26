---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-TWO-ATTACKERS-ON-ONE-BODY-IN-ONE-TICK-ONLY-THE-LAST-IS-NAMED
phase: open
date: 2026-12-25
tags: [combat]
---

# TCK-20261225-TWO-ATTACKERS-ON-ONE-BODY-IN-ONE-TICK-ONLY-THE-LAST-IS-NAMED

## Title
Two attackers on one body in one tick: only the last one is named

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
files 3; src small; layers 1

## Request Summary
`CombatUpdate.merge` keeps the later hit's `attacker_id`. Readers of that field name one of two attackers: the CAUGHT_FLEEING row (`hit_events.py`), and the review and cause records through `tick_facts.attacks`, which also gives the whole tick's damage to that one attacker. By reading; not executed. `combat_damage` already reads each `FightBlow`.

## Scope
Make the three readers name every attacker. A blow carries no opportunity-attack flag, so CAUGHT_FLEEING needs a way to know which hit was one.

## Out of Scope
Who is credited with a kill.

## Acceptance Criteria
Two attackers on one body in one tick are both named by each of the three readers, each with its own damage.

## Related Tickets
TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM

## Related Docs
docs/engine/known_limitations.md

## Related Stored Artifacts
None

## Related Code Areas
src/observability/tick_facts.py; src/observability/hit_events.py

## Assumptions / Open Questions
None

## Durable state, lifecycle and clocks
No new state.

## Problem
Readers of the merged update name only the last attacker of a tick.
## Approach
Read the `FightBlow` records.
## Revert Path
Revert the PR: observers only.
## Implementation Notes
The same merge has a second case (rpg-implementer-3, 2026-12-25, by reading; not executed): an attack with splash writes an update on the caster itself that names the caster as attacker. Merged after a real hit on the caster in that tick, it makes the caster its own last attacker. Check who then counts as its foe, and add a row for it.
## Test Summary
## Files Changed
## Completion Summary
