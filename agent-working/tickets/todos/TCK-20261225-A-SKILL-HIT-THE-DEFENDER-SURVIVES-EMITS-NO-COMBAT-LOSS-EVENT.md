---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-A-SKILL-HIT-THE-DEFENDER-SURVIVES-EMITS-NO-COMBAT-LOSS-EVENT
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-SKILL-HIT-THE-DEFENDER-SURVIVES-EMITS-NO-COMBAT-LOSS-EVENT

## Title
A skill hit the defender survives emits no COMBAT_LOSS event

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
files 4; src small; layers 1

## Request Summary
Found by the independent review of the skill-blow learning change; older than that change.

## Scope
Emit the event for every blow that damages a surviving defender, whatever action carried it. The single-target skill blow has it since TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT; area, group and opportunity blows are left.
The same blows also lose the victim's grudge, bond and defeat count: they put them on a field of the combat update that no apply step reads (seen in the code on 2026-12-29). They should use the shared victim update of the single-target blow, and the area blow its shared hunt step.

## Out of Scope
No code in this filing.

## Acceptance Criteria
1. A surviving skill hit records the same event a plain attack does; a blow that does no damage records none (control).

## Related Tickets
- TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts


## Related Code Areas
src/engine/pipeline_phases/actions.py (_combat_loss_events and its caller)

## Assumptions / Open Questions
Read: the caller adds the events only when the action is ATTACK.

## Durable state, lifecycle and clocks
To be decided with the design.

## Problem
Causal memory learns a loss from a plain blow and nothing from a skill blow.

## Approach
A design answer first where one is named, then one rule for every kind.

## Revert Path
Revert the PR.

## Implementation Notes


## Test Summary


## Files Changed


## Completion Summary

