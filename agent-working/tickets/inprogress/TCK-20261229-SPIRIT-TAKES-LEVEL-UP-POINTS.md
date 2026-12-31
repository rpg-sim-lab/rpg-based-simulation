---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS

## Title
Spirit takes level-up points

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-20; layers 2

## Request Summary
Owner: the nine attributes version 2, #1093 8171585807. Spirit is the defence against magic. Once a body can meet magic, it may put points there.

## Scope
1. Spirit joins the data list of attributes open to points.
2. Its reason, as data: the body was hurt by magic.

## Out of Scope
New uses of spirit, healing magic, charisma.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: a body that was burned in its fights puts more into spirit than its twin that met only weapons, and takes less from the next fireball.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE and TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (first)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
data/content/progression/progression_settings.yaml; src/engine/level_up_choice.py

## Assumptions / Open Questions
Whether a body stores what kind of blow hurt it. If not, the plan proposes the smallest record or waits for the card per creature.

## Durable state, lifecycle and clocks
None planned; see the question.

## Problem
Nothing lets a body answer an enemy with magic by growing.

## Approach
Data list and one reason.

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
