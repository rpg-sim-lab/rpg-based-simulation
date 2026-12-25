---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261224-ANOTHER-BODYS-HIT-IN-THE-SAME-TICK-ENDS-A-FIGHTERS-RIGHT-TO-STRIKE-BACK
phase: open
date: 2026-12-24
tags: [combat]
---

# TCK-20261224-ANOTHER-BODYS-HIT-IN-THE-SAME-TICK-ENDS-A-FIGHTERS-RIGHT-TO-STRIKE-BACK

## Title
Another body's hit in the same tick ends a fighter's right to strike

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
files 5; src small; layers 1

## Request Summary
Found while writing the scenario of TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN; filed on rpg-planner-ubuntu's word.

A person and a wild animal may strike each other when one hunts the other or when either hit the other recently. The hit record of a body keeps its latest hit only. When two bodies attack a third in one tick, the first one's hit replaces the record, so the second is refused `FRIENDLY_FIRE_ILLEGAL` although it hit the same body the tick before.

Seen in a staged scene (real kernel, default flags, seed 42, one tick): two guards beside a wolf, the wolf's record naming both guards for the tick before, all three with a swing ready. The wolf survived the first guard's hit, and the second guard was refused. How often a real world reaches this is not measured.

The record keeps one striker per tick unless the hit was a group hit. The danger reports of #1308 already name every striker of a tick, so the facts are available elsewhere.

## Scope
- CONFLICT-03: permission belongs to the pair, so another body's hit must not end it.
- A group hit already records every attacker (divergence 2.148). Two separate hits in one tick, or a later hit inside the recent-hit window, are the gap.
- A scenario with a control: two separate attackers of one wild body in one tick, both allowed.

## Out of Scope
Who may start a fight; the length of the recent-hit window.

## Acceptance Criteria
1. A body that hit another within the window may still strike it after a third body's hit lands, in both directions of the pair.
2. A body that never hit the other, and was never hit by it, gains no permission.

## Related Tickets
- TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING: it gives a guard that holds a report its own reason to strike, which may cover the common case. A body that only struck, or was itself the victim, holds no report. Read this ticket again after that change merges.
- TCK-20261103-A-GROUP-HIT-RECORDS-ONLY-ITS-FIRST-ATTACKER (divergence 2.148)

## Related Docs
docs/mechanics/02_combat_laws.md; docs/guidelines/intentional_divergences.md 2.148

## Related Stored Artifacts
None

## Related Code Areas
src/engine/patches.py (CombatPatch.apply); src/engine/observed_acts.py (attacked_me_recently); src/engine/hostility.py (recently_fought, attack_allowed)

## Assumptions / Open Questions
- Whether the record keeps several recent hits, or the actions pass judges permission by the start-of-tick record.
- Damage appraisal and "coming for me" read the same record, so a wider record changes them too.

## Durable state, lifecycle and clocks
To be stated at plan time. The record is `CombatComponent.last_hit_*`, dated by the tick of the hit.

## Problem
A fighter loses its right to strike because someone else struck first in the same tick.

## Approach
To be planned.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
