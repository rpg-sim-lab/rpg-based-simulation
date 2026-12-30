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
Intelligence and wisdom take points from a body with magic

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
Owner: the nine attributes version 2, #1093 8171585807. A body that knows a magic skill may put points into intelligence and wisdom; others may not, because the two do almost nothing for them yet. The small uses of the page come in the same change.

## Scope
1. The data list of open attributes gets a condition by name: knows a magic skill.
2. The rest of a magic skill gets shorter with wisdom: 3% a point, at most one and a half times as quick.
3. Firmness gets a factor of 1% a point of wisdom, at most 1.25.
4. Plans held at once: one more at 25. Worries, side plans and reserved depth stay as at 5, whatever the attributes. Today ten points double the plans.
5. All as rows of the attribute uses table.

## Out of Scope
A shorter lesson (with the lengths of actions), learning kinds from fewer fights, elements, wounds that weaken magic.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: after the same levels a body with a fireball grows its magic and wins sooner than its twin without points in it; a body without magic places nothing there.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO, TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE, TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE (first)
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (first: its gift for magic decides who may learn a fireball)
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE (first: else a mage thinks himself weak and runs)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/level_up_choice.py; src/strategy/cognition_capacity.py; the place that sets a skill's rest

## Assumptions / Open Questions
Whether plans, worries and the rest of the capacity formula are read live for every body: the plan checks it first.

## Durable state, lifecycle and clocks
None new.

## Problem
Points in magic would be wasted on most bodies, and a few points more would double the plans a body holds.

## Approach
The condition is a word the code knows, used by a data row.

## Revert Path
Revert the PR.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
