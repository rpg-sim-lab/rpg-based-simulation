---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261225-INVADER-ALIGNMENT-RATES-WILD-FAUNA-AND-NEUTRAL-BODIES-AS-ENEMIES
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-INVADER-ALIGNMENT-RATES-WILD-FAUNA-AND-NEUTRAL-BODIES-AS-ENEMIES

## Title
Is it meant that goblin_warband and undead_remnants rate `neutral` and `wild_fauna` bodies as enemies?

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Asked by rpg-planner on the species-relation fix. Both factions have alignment `invader`, and `FactionSemanticsService.is_hostile` (src/content_semantics/faction.py:196-201) makes an invader hostile to every non-invader, so their perspectives' unlabelled pairs toward `neutral` and `wild_fauna` fall back to `enemy`. The `wild_fauna` entry in data/content/social/factions.yaml says the opposite: "no faction is hostile to them and they are hostile to none".

## Scope
Decide whether this is meant. If not, correct the data or the fallback; if it is, correct the `wild_fauna` comment.

## Out of Scope
- Any change before the decision.

## Acceptance Criteria
- A recorded decision, and the comment and the behaviour agree.

## Related Tickets
- TCK-20261216-A-SPECIES-RELATION-LOWERS-AN-UNLABELLED-ENEMY-PAIR-TO-THREAT (surfaced by its pair listing)

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- None.

## Related Code Areas
- data/content/social/factions.yaml
- src/content_semantics/faction.py:177

## Assumptions / Open Questions
- Not checked: whether any `wild_fauna` body is refused a faction verdict anyway as a wild creature (decision 47), which would leave only the label.

## Durable state, lifecycle and clocks
None.

## Problem
src/content_semantics/faction.py:196-201 and the wild_fauna comment in data/content/social/factions.yaml disagree.

## Approach
Decide, then fix the side that is wrong.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Ruling 2026-12-25
Wild animals and neutral folk are no enemies by alignment; a kind that hates all living says so in its own data row. Small PR after scored brain PR 2. (rpg-designer, shown to the owner without objection, #1093 8067514804.)

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. The fallback still exists (`faction.py:195-200`). For wild creatures only the label is left. Open question for rpg-designer: do invaders count neutral factions as enemies?

## Ruling 2027-01-02 (rpg-designer)
An invader is not hostile to wild animals or to neutral bodies unless a row says so: the comment in `factions.yaml` is right, the fallback is wrong. They still hunt them for food and fight back when attacked. Build it inside TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO: with each kind's own list the guess from the faction's alignment goes, at least for these pairs. Control: goblins still attack the people their list or a row names. Close this ticket with that one.
