---
status: historical
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-A-MULTI-ATTACK-KILL-TRACES-THE-LAST-ATTACKERS-REWARD-CLASS-BUT-PAYS-THE-FIRST
phase: done
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-A-MULTI-ATTACK-KILL-TRACES-THE-LAST-ATTACKERS-REWARD-CLASS-BUT-PAYS-THE-FIRST

## Title
A multi-attack kill traces the last attacker's reward class but pays the first attacker

## Status
DONE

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

## Disposition
SUPERSEDED

## Disposition Rationale
TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE (commit dbfa9cc13a29391c9c29d27ae790b903a2393131) deleted the reward classification and both trace keys, `REWARD_SOURCE` and `REWARD_CATEGORY`. Correcting those two keys was this ticket's whole scope, so nothing is left to fix. Who gets paid is unchanged: the first valid attacker receives the kill reward, pinned by `tests/unit/combat/test_kill_xp_sites.py::test_a_multi_attack_kill_pays_the_first_attacker_and_records_one_blow_per_attacker`. rpg-planner-ubuntu approved closing it as obsolete on 2026-12-24.

## Implementation Notes
None.

## Test Summary
No test of its own. The payment test named above passes with the keys deleted.

## Files Changed
none — decision-only

## Completion Summary
Closed without a change: the two trace keys it wanted corrected no longer exist.
