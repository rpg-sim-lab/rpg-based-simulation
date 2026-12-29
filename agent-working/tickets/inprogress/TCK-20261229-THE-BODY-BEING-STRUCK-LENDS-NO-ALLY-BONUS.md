---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS
phase: implement
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS

## Title
The body being struck lends its striker no ally bonus

## Status
IN_PROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 1-15; layers 1

## Request Summary
A blow gets +0.10 attack when a familiar body stands beside the striker (Bible 02, "Bond Synergy": an adjacent ALLY). The code takes any familiar body, also the one being struck. Two bodies that fight each other for a while grow familiar, so in a long duel both hit about a tenth harder.

## Scope
1. The familiar body that lends the bonus is on the striker's side: never the body being struck, and none that the striker fights now. Use the existing reading of who stands on one's own side; add no second one.
2. Bible 02 and the damage formula contract say it in one clause.

## Out of Scope
How familiarity grows between enemies. The size of the bonus.

## Acceptance Criteria
- [ ] Real kernel, two kinds: in a long duel every plain blow does the same damage; on the old code the later ones do more.
- [ ] Control: a familiar friend beside the striker still lends the bonus.
- [ ] The magic scene (TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE) no longer switches the bonus off.

## Related Tickets
- TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE (first; its scene showed the defect)

## Related Docs
docs/mechanics/02_combat_laws.md, docs/mechanics/damage_formula_contract.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
src/engine/combat.py, src/engine/side_defence.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
In the scene of the magic change a mage's fireball did 15, 15, 17, 17, 17 to the same guard (check q1157).

## Approach
See Scope.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
