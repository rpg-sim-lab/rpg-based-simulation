---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS

## Title
The body being struck lends its striker no ally bonus

## Status
DONE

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
- [x] Real kernel, two kinds: in a long duel every plain blow does the same damage; on the old code the later ones do more.
- [x] Control: a familiar friend beside the striker still lends the bonus.
- [x] The magic scene (TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE) no longer switches the bonus off.

## Related Tickets
- TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE (first; its scene showed the defect)

## Related Docs
docs/mechanics/02_combat_laws.md, docs/mechanics/damage_formula_contract.md

## Related Stored Artifacts
plan.md (short, for the worker) in the ticket's stored artifacts folder.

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
The bond part of the attack modifiers now asks `_stands_with` in the combat system: alive, not the defender, of the striker's party or on its side (`on_own_side`), and not one the striker fights now. The loop over the bonds is unchanged.

"Fights now" is the striker's own target or a hit either way within the engagement hold. A friend that steps up beside the striker lends at once: the wider reading `is_engaged` with a tick would take its step for an attack.

A shared party counts because parties may form across factions that have no tie in the data (found by the fresh reviewer); it is the same test that keeps party members from striking each other.

## Test Summary
On the old code (commit 3b268c56de, job q1211): 9 failed, 4 passed. In the duel the human's plain blow was 12 for 11 blows and 14 after, the goblin's 12 for 10 blows and 14 after; the friend controls passed. On the fixed code: 6726 passed, 3 skipped over the unit folders of combat, engine, social, tactical and tools, the static tests and both scenes (job q1213); after the party correction 2614 passed over combat, tools, static and both scenes, type check clean (job q1220).

## Files Changed
- `src/engine/combat.py`
- `docs/mechanics/02_combat_laws.md`, `docs/mechanics/damage_formula_contract.md`
- `tests/unit/combat/test_bond_synergy_needs_the_strikers_side.py` (new)
- `tests/mechanic_scenarios/test_the_struck_body_lends_no_ally_bonus_through_the_real_tick.py` (new)
- `tests/mechanic_scenarios/test_magic_meets_spirit_not_armour_through_the_real_tick.py` (the line switching the bonus off is gone)

## Completion Summary
The bonus now comes only from a living body of the striker's own party or side that it does not fight. Blows in a long duel no longer grow; friends lend as before.
