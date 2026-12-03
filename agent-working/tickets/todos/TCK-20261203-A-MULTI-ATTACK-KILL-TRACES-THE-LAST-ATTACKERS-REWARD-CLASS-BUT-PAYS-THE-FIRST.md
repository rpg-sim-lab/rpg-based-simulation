---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-A-MULTI-ATTACK-KILL-TRACES-THE-LAST-ATTACKERS-REWARD-CLASS-BUT-PAYS-THE-FIRST
phase: open
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-A-MULTI-ATTACK-KILL-TRACES-THE-LAST-ATTACKERS-REWARD-CLASS-BUT-PAYS-THE-FIRST

## Title
A multi-attack kill traces the last attacker's reward class but pays the first attacker

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner from lane A's levelling step 2 work (inspected on 078210b4b). In resolve_multi_attack (src/engine/combat.py ~380), the REWARD_SOURCE/REWARD_CATEGORY trace keys come from classifying with the loop variable `attacker`, which is the LAST attacker. The KILL_REWARD is lifted to the FIRST attacker (movement.py:175). Step 2's kill_xp correctly reads the first attacker.

## Scope
Make the trace keys describe the attacker that receives the reward.

## Out of Scope
Levelling pace; any XP grant change.

## Acceptance Criteria
1. A test: in a multi-attack kill, the trace's reward keys match the receiving (first) attacker.
2. Any trace-test expectation change is an owner ask.

## Related Tickets
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
/mnt/data2/rpg-measure/fightxp/out5/extractor_characterization_field_diff.out (sha256 d814dd7c, executed under S9 #1045 7374348434).

## Related Code Areas
src/engine/combat.py (resolve_multi_attack); src/engine/movement.py

## Assumptions / Open Questions
Inspected and inferred from one fixture world; confirm with a focused test first.

## Durable state, lifecycle and clocks
None.

## Problem
See Request Summary.

## Approach
A red test first, then the smallest fix.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
