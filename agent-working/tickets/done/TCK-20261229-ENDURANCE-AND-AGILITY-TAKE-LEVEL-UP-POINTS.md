---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS

## Title
Endurance and agility take level-up points

## Status
DONE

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
agent-working/stored_artifacts/TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS/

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
All on the RPG host queue, code as merged except where named:
- q1316 (all mechanic scenes, on the commit before the event wording): 1,037 passed, 1 known red (`test_defeat_deaths_are_recorded_in_unscripted_corpus_play`, dated to 2027-01-31), 3 expected failures.
- q1323 (units, architecture, static checks, own scene, mypy): 10,434 passed, 2 failed, mypy 0. Both failures were test expectations: one said "more points" where strength and endurance get the same number, one still picked its cases by the attribute with the most points. Repaired: q1329 (progression and observability units) 1,962 passed, 1 failed, because the second test, with its small random share, found no case to check; the share is larger in that test now. Recheck of the progression units: q1331, 350 passed, 0 failed.
- q1324 (integration and simulation quality): 1,340 passed.
- Before the review: q1312 7,641 passed with 3 expectations of the old split, repaired; q1315 925 passed.
- Changed expectations: `test_leveling` (health, attack and defence for 4, 4, 2, 2), `test_level_up_growth` and `test_progression_settings_in_data` (new table, flights reason, reasons against the usual share), `test_level_up_split_follows_bravery_through_the_real_tick` and `test_progression_regression` (four attributes).

## Files Changed
- data/content/living/species.yaml
- data/content/progression/progression_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/attribute_progression_contract.md
- src/content/schema.py
- src/content/settings_schema.py
- src/core/enums.py
- src/engine/level_up_choice.py
- tests/helpers/level_up.py
- tests/mechanic_scenarios/test_a_body_places_its_level_up_points_by_its_life.py
- tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_leveling.py
- tests/unit/progression/test_progression_settings_in_data.py
- tests/unit/quest/test_progression_regression.py

## Completion Summary
Strength, vitality, endurance and agility take the 12 points of a level, placed by the body itself; before, strength and vitality shared 10 and endurance got a fixed 2. Remembered flights are a reason of their own, and bravery, fights, flights and wounds each say in data how they push each of the four. The level event names the reasons for every attribute that got more than its share. The orc and goblin word `medium_low`, which had silently no effect, is corrected, and an unknown word now stops the load.

Known and left: a body of medium wits with flights as its only reason still places 4, 4, 2, 2; fight length between high levels was not measured; the parity entry PROG-066 still has its old wording (ledger once per milestone). Next: TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES, then TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS.
