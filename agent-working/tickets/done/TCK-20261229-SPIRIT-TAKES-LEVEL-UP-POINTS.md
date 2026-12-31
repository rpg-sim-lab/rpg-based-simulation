---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS

## Title
Spirit takes level-up points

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
files 4; src 1-20; layers 2

## Request Summary
Owner: the nine attributes version 2, #1093 8171585807. Spirit is the defence against magic. Once a body can meet magic, it may put points there.

## Scope
1. Spirit joins the data list of attributes open to points.
2. Its reasons are kind, taste and chance. The kind's word for it on a species row is `willpower`, named in data. (Corrected: "the body was hurt by magic" has no source, no body stores it; see investigation.md.)

## Out of Scope
New uses of spirit, healing magic, charisma.

## Acceptance Criteria
- Real kernel, default flags, two kinds, judged by the final result, with a control: bodies of one kind place their points differently, and a body that grew spirit takes less from a fireball than its twin that grew none, a weapon blow the same. (Was: a burned body puts more into spirit. No body stores that magic hurt it; changed by rpg-designer, 2026-12-31.)
- Over 300 calculated bodies a dwarf places more spirit on average than the same body as a human.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE and TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (first)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS/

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
- Spirit is last in `open_attributes`; the gains are 3, 3, 2, 2, 1, 1; all four push rows hold 0 for it.
- `kind_word` is a new map in the level-up choice settings, empty by default. A key that is not open is refused by the schema; a name that is no foundation attribute stops the catalog load.
- The first acceptance criterion compared a burned body with its twin. As planned, the proof is instead: a body that grew spirit takes less from one fireball than the same body with its start spirit, and the same from a weapon.
- The scene places the grown attributes on the mage scene's defender, so that only the attributes differ between the two arms.

## Changed expectations
Rule for all: spirit is open and the gains of a level are 3, 3, 2, 2, 1, 1 (was 3, 3, 2, 2, 2).

| Test | Old | New |
|---|---|---|
| level-up growth: split with no reason | 3,3,2,2,2 | 3,3,2,2,1,1 |
| level-up growth: small wits, five levels | 15,15,10,10,10 | 15,15,10,10,5,5 |
| level-up growth: bravery 1 and 0 | 5,2,2,1,2 and 1,4,2,3,2 | 5,2,2,1,1,1 and 1,4,2,3,1,1 |
| level-up growth: flights alone | 2,3,3,2,2 | 2,3,3,2,1,1 |
| level-up growth: one and three levels at bravery 0.9 | 4,2,2,2,2 and 12,6,6,6,6 | 4,2,2,2,1,1 and 12,6,6,6,3,3 |
| level-up growth: event payload | perception 2 | perception 1, spirit 1 |
| level-up growth: another total of gains | vitality 7 | vitality 6, spirit 1, so the total stays 18 |
| settings in data: open attributes, push rows, gains | five attributes, perception 2 | six, perception 1, spirit 1 |
| old quest regression: a level's points | 3,3,2,2,2 | 3,3,2,2,1,1 |
| taste alone: two bodies of one kind differ | in perception | in perception and in spirit |
| settings in data: every species word has a push | read under the attribute's name | read under the name in the map |
| scene: bravery splits the points | 2,4,2,2,2 and 4,2,2,2,2; wolf 3,3,2,2,2 | 2,4,2,2,1,1 and 4,2,2,2,1,1; wolf 3,3,2,2,1,1 |

## Findings of the fresh review
- Known limit: each level is rounded to whole points by itself, so a small push on an attribute of weight 1 vanishes at every level. By calculation (20,000 bodies, five levels) 77 of 100 dwarves and 78 of 100 humans have exactly 5 more spirit; the averages are 5.5 and 5.2. rpg-designer: this ships, and TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS follows at once.
- Repaired: the load check asks the name of every open attribute (a missing map would have silenced every kind's word), the test of a kind without the word reads the push itself, the dwarf and the human of a pair share their draws.

## Test Summary
On edbd061934, main merged in:
- All unit folders, architecture and static tests: 15,850 passed, 5 skipped; mypy passed.
- All mechanic scenes: 1,043 passed, 1 failed (`test_defeat_deaths_are_recorded_in_unscripted_corpus_play`), 3 xfailed, 1 xpassed.
- Integration and simulation quality: 1,602 passed, 1 failed (`test_bravery_quartile_combat_rate_2x`), 74 skipped, 3 xfailed.
- Both failures are on the list of known reds of main.
- Code health, 17 import contracts, clock and literal guards passed.

## Files Changed
- data/content/progression/progression_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/content_usage_matrix.md
- docs/simulation_quality/event_type_coverage.md
- src/content/matrix_settings.py
- src/content/progression_settings.py
- src/content/repository.py
- src/content/settings_schema.py
- src/engine/level_up_choice.py
- src/observability/hit_events.py
- tests/mechanic_scenarios/test_a_body_that_grew_spirit_takes_less_from_a_fireball.py
- tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py
- tests/unit/observability/test_event_shapers.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_leveling.py
- tests/unit/progression/test_progression_settings_in_data.py
- tests/unit/quest/test_progression_regression.py

## Completion Summary
Spirit is the sixth attribute that takes level-up points, one of twelve with no reason; a body's kind (its word is willpower), taste and chance move it. A body that grew spirit takes less from a fireball and the same from a weapon. Known limit: small pushes vanish in the rounding of each level; TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS follows.
