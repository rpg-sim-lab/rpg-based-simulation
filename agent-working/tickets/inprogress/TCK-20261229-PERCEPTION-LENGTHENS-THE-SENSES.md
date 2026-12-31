---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES

## Title
Perception lengthens the senses and takes points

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
files 6; src 1-20; layers 2

## Request Summary
Owner: the nine attributes version 2, #1093 8171585807. A body sees, hears and smells 1% farther for each point of perception above 5, at most a quarter farther, so perception has a use and opens to points.

## Scope
1. The one gate of the senses divides the distance by the body's factor before the fall-off; touch is left out.
2. The factor is a row of the attribute uses table. At night a person sees another at 6.5 tiles at 5, 7.2 at 15, 8.1 at most.
3. Leads kept: one more at 25 in place of one more per three points.
4. Perception joins the open attributes, with its reason as data.

## Out of Scope
The ten-tile limit of the search, which stays; stealth; new senses.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: at the same distance at night the keen body notices and acts on an enemy that its twin does not; at 5 nothing changes.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE and TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (first)

## Related Docs
docs/mechanics/01_entity_anatomy.md section 2; docs/mechanics/attribute_progression_contract.md; docs/world_rules/knowledge-agency/perception.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES/

## Related Code Areas
src/world/perception/gate.py; src/strategy/cognition_capacity.py

## Assumptions / Open Questions
None open. Rulings by rpg-designer, 2026-12-31: a body at 5 or below senses as today; the 12 points of a level start from strength 3, vitality 3, endurance 2, agility 2, perception 2; bravery pushes perception by -0.2, fights, flights and wounds do not.

## Durable state, lifecycle and clocks
None new.

## Problem
Perception changes almost nothing a body can do.

## Approach
One factor in the one gate, for every body alike.

## Revert Path
Revert the PR.

## Implementation Notes
Built as planned: one row and one word in the attribute uses table (it takes no negative amount), the factor asked for in the gate alone, perception open with its pushes and gains. No new event: `level_up` carries every grown attribute.

At medium wits one push of 0.3 alone (fights, or wounds) no longer moves a point between strength and vitality over one level, so those two unit tests use a large-wits kind.

## Changed expectations
Rule: the gains are 3, 3, 2, 2, 2 (were 4, 4, 2, 2), perception is open, the table has nine rows (was eight). Order: strength, vitality, endurance, agility[, perception].

| Where | Old | New |
|---|---|---|
| level-up, no reason / small wits | 4,4,2,2 | 3,3,2,2,2 |
| level-up, small wits, five levels | 20,20,10,10 | 15,15,10,10,10 |
| bravery 1.0 / 0.0 alone | 7,2,2,1 / 2,5,2,3 | 5,2,2,1,2 / 1,4,2,3,2 |
| bravery 0.9 / 0.1 (also the scene) | 6,3,2,1 / 2,5,2,3 | 4,2,2,2,2 / 2,4,2,2,2 |
| bravery 0.9, three levels | 18,9,6,3 | 12,6,6,6,6 |
| flights alone, large wits | 3,4,3,2 | 2,3,3,2,2 |
| flights named for endurance | endurance = strength | that equality is dropped |
| height test, strength without the height part | 7 | 5 |
| fights and wounds alone | a human | a dragonkin |
| data: open attributes, push rows, gains | four | five, as in Approach |
| another total of gains (two tests) | no perception | perception added |
| a copied attribute-use row is refused as | row 9 | row 10 |
| kind word alone, the staged push for "medium" | 0.3 | 0.6 (0.3 no longer moves a point) |
| chance alone | moves a point at 0.15 | moves none at 0.15; the test stages 0.5 |
| `test_leveling` one and two levels: max health, attack | 121, 14.5 and 130, 16.5 | 119, 14.0 and 126, 15.5 |

## Findings, settled by rpg-planner
- **Leads left out** (fresh review): the limit on leads by perception is computed by code that nothing calls (TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER); every body holds the default 8. The planned row changed nothing in play, so it, its code and its sentences are out again. Whether perception should decide the number of leads belongs to that ticket.
- The scene of a human that fled its fights had one body, and whole points hid its push over a single level. A calculation of 3,000 bodies with their own tastes shows that a life counts as much as before (a remembered flight adds about 1.4 endurance in five levels, a won fight about 2.2 strength), so no number changes. The scene now compares twelve humans, each with both lives.
- `test_defeat_deaths_are_recorded_in_unscripted_corpus_play` is a known red of main (`tools/test_architecture/slow_known_reds.yaml`, ticket TCK-20261229-NO-BLOW-ENDS-IN-A-DEFEAT-ANY-MORE).

## Test Summary
Unit tests of the gate, content rows and level-up; one scene (two kinds, night, control by day).

## Files Changed
Gate, capacity, derived-stat targets, content schema, two content files, tests, ch01, ch04, progression contract, perception and bounded-cognition contracts, world rule, divergence 2.350.

## Completion Summary
Not started.
