---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS

## Title
Endurance and agility take level-up points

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
files 5; src 1-20; layers 2

## Request Summary
Owner: the nine attributes version 2, #1093 8171585807. Once running costs breath and a quick body strikes sooner and is grazed more, endurance and agility each have a use, so a body may put its points there too. Endurance stops growing by a fixed amount.

## Scope
1. Endurance and agility join strength and vitality in the data list of attributes open to points.
2. The kinds' points per level keep their total: endurance's fixed gain becomes points the body places.
3. The choice gets its reasons for both, as data: out of breath in fights or flights, blows taken, blows that came too late.

## Out of Scope
Other attributes, new uses, deep balance.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: bodies whose lives gave them different reasons place points differently after the same levels; with the two attributes closed they place them as before.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO, TCK-20261228-RUNNING-COSTS-BREATH and TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE (all three first)
- TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE (after)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
data/content/progression/progression_settings.yaml; src/engine/level_up_choice.py

## Assumptions / Open Questions
Which facts about a body's past fights are already stored; a reason that needs a new stored fact is left out.

## Durable state, lifecycle and clocks
None new.

## Problem
Two attributes with a use cannot be chosen.

## Approach
Data list first, reasons second; no kind or role is named in code.

## Revert Path
Revert the PR.

## Implementation Notes
Built to plan.md; numbers are the designer's first values. One check beyond the plan: `kind_push` must give a push for each signal level and no other word, so a missing one stops the load rather than a tick. Schema version `progressionsettings.v6`. No event was missing: `level_up` already carries every attribute's points. For a medium-wits body the flights push alone (one level, no other reason) rounds back to 4, 4, 2, 2; it moves points together with taste, chance or another reason.

## Test Summary
Level-up units, data checks and real-kernel scenes (plan in the stored test_plan.md); queued checks over progression, content, engine, quest, core, observability, architecture and the level-up scenes.

## Files Changed
`data/content/progression/progression_settings.yaml`, `data/content/living/species.yaml`, `src/engine/level_up_choice.py`, `src/core/enums.py`, `src/content/schema.py`, `src/content/settings_schema.py`, `docs/mechanics/01_entity_anatomy.md`, `docs/mechanics/attribute_progression_contract.md`, `docs/guidelines/intentional_divergences.md` (2.348), level-up tests and `tests/helpers/level_up.py`.

## Completion Summary
Not started.
