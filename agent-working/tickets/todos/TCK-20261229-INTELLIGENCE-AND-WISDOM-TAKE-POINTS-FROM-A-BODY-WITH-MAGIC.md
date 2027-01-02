---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-INTELLIGENCE-AND-WISDOM-TAKE-POINTS-FROM-A-BODY-WITH-MAGIC
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-INTELLIGENCE-AND-WISDOM-TAKE-POINTS-FROM-A-BODY-WITH-MAGIC

## Title
Intelligence and wisdom take points from a body that follows the way of magic

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 8; src 20-60; layers 2

## Request Summary
Owner: the nine attributes version 2, #1093 8171585807. A body that follows the way of magic may put points into intelligence and wisdom; others may not. What counts is the path it sees itself on, what it takes itself to be and will be: not its weapon, its present blow or a spell it knows (owner, rpg-private#2 8278778528; refines the first wording, "knows a magic skill"). The small uses of the page come in the same change.

## Scope
1. One question with one home, "which way of fighting does this body follow?". Now it is answered by the class stored on the body, for a world body without one by its archetype's row. Later it also answers the wish of a body (known paths, ways of fighting), at half the push; no reader changes then. Nothing tests a weapon or a skill list.
   - A path row in data opens attributes beyond the common list and gives pushes. First row, the way of magic: opens intelligence and wisdom; intelligence +0.5, strength -0.5. Every other path has no row and grows as today.
   - The push is a reason of its own, `path`, multiplier 1 in every band of wits, named in the level-up event. Gains: intelligence 3, wisdom 1.5; for both, temperament, fights, flights and wounds count 0. The species' word for intelligence counts, wisdom has none.
   - A body that changes its path grows the new way from then on; what it placed stays.
2. The rest of a magic skill gets shorter with wisdom: 3% a point, at most one and a half times as quick.
3. Firmness gets a factor of 1% a point of wisdom, at most 1.25.
4. Plans held at once: one more at 25. Worries, side plans and reserved depth stay as at 5, whatever the attributes. Today ten points double the plans.
5. All as rows of the attribute uses table.

## Out of Scope
A shorter lesson (with the lengths of actions), learning kinds from fewer fights, elements, wounds that weaken magic.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: after the same levels two kinds on the way of magic win sooner than their twins without the path. Controls: a mage whose staff is taken away still places in intelligence; a swordsman who learns the fireball, one who picks up a staff, and a wolf place nothing there.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO, TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE, TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE (first)
- TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC (first: before it, the points would make a mage weaker)
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (first: its gift for magic decides who may learn a fireball)
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE (first: else a mage thinks himself weak and runs)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/level_up_choice.py; src/strategy/cognition_capacity.py; the place that sets a skill's rest

## Assumptions / Open Questions
Which world bodies have neither a class nor an archetype that names one: they have no path and grow as today; the plan lists them. Whether plans, worries and the rest of the capacity formula are read live for every body: the plan checks it first.

## Durable state, lifecycle and clocks
None new.

## Problem
Points in magic would be wasted on most bodies, and a few points more would double the plans a body holds.

## Approach
A path is a data row; the code knows one question and no kind, class or weapon by name.

## Revert Path
Revert the PR.

## Watch
Share of points by attribute and path in the daily growth table. Wrong if: bodies of magic win less often than others of their kind and level.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
