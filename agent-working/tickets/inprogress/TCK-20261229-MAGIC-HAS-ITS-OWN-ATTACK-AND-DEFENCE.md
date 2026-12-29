---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE

## Title
Magic has its own attack and defence

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 22; src 100-250; layers 3

## Request Summary
Approved by the owner on 2026-12-29 (#1093 8171585807): magic apart from the body, with magic defence from spirit, before the level-up points are merged. Today there is one attack number, so strength and a sword make a fireball stronger. This is also the change that makes strength count for physical blows only (#1093 8170953266).

## Scope
1. Magic attack = 8 + 0.5 per point of intelligence. No strength, no weapon. A magic skill multiplies it.
2. Magic defence = 2 + 0.3 per point of spirit. Armour and vitality do not stop magic.
3. A body picks its blow against the defence that blow meets.
4. An element is a mark on a magic skill's row, without effect for now. The unused sums for "elemental" and "mixed" skills go.
5. A magic blow wears neither the weapon nor the armour.

## Out of Scope
Weakness of a kind against an element; a plain magic blow; staffs; wounds that weaken magic; how strong a mage looks (own ticket); opening intelligence or spirit to points; a first number of its own for a kind, until a kind needs one.

## Acceptance Criteria
- A beginner's fireball does 15 to an ordinary body.
- The same fireball from a body with 50 more strength and a sword does the same damage; against a body in plate armour too.
- A class or breakthrough that gives intelligence or spirit counts too.
- Each point of intelligence and of spirit moves the number as the table says, and a change of the row moves it without code.
- A body with a fireball picks it against an armoured enemy and its physical blow against one with much spirit, when the numbers say so.
- Physical blows and physical skills do exactly the same damage as before.
- Real kernel, default flags, two kinds or more, a final result and a control.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- Builds on TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE.
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE counts magic when a body judges a fight.
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
Mechanics Bible 01 (derived combat stats) and 02 (damage formula), the damage formula contract, the attribute progression contract.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE/`

## Related Code Areas
The derivation of combat stats, the blow choice, the damage sum, the builder.

## Assumptions / Open Questions
Magic pierces armour from the first day. Only Fireball is magical today, so few fights change.

## Durable state, lifecycle and clocks
None. Both numbers are worked out from saved attributes when a blow is chosen and when it lands.

## Problem
A fireball starts from the one attack number: 16 at strength 5, 40 at strength 55.

## Approach
Two rows in the attribute table, two first numbers in the combat settings, and one question: which attack and which defence does this blow use.

## Revert Path
Revert the PR; no save is touched.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
