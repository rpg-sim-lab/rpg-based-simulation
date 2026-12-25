---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT
phase: done
date: 2026-12-25
tags: [combat]
---

# TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT

## Title
A skill blow teaches neither body the outcome of the fight

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src small; layers 1

## Request Summary
Only a plain attack writes combat learning. A skill exchange teaches nothing, so a fight of skill blows never becomes FOUGHT for either body (found by source read while planning the level-up grant; rpg-planner ruled it its own ticket, to land before the grant).

## Scope
A plain blow and a skill blow run the same learning, from one place and not a copied call.

## Out of Scope
Opportunity and group blows, which also teach nothing today; say so in the PR. The level-up grant; how a fight outcome is classified.

## Acceptance Criteria
1. A fight of skill blows ends as FOUGHT for both bodies.
2. Plain blows teach what they teach today.
3. One real-kernel scenario with default flags, with two kinds of body (#1093 8030177117); the control is today's code.

## Related Tickets
- TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL (lands after this)

## Related Docs
docs/mechanics/04_strategic_cognition.md section 13.5a

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-SKILL-BLOW-TEACHES-NEITHER-BODY-THE-OUTCOME-OF-THE-FIGHT/

## Related Code Areas
src/engine/domain/skill_actions.py; src/engine/domain/combat_actions.py; src/domains/combat_engagement/learning_outcome.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new field; the existing opponent memory gains writes from skill blows.

## Problem
More bodies with skills would mean fewer bodies that learn from fights.

## Approach
One function both actions call.

## Revert Path
Revert the PR.

## Implementation Notes
`with_fight_learning` (combat_engagement/learning_outcome.py) holds the flag gate and the outcome rule, moved out of `execute_attack` unchanged; the plain attack and the skill action both return through it.
Still teaching nothing: opportunity, group and area blows (an area attack's primary target too), filed as TCK-20261225-OPPORTUNITY-GROUP-AND-AREA-BLOWS-TEACH-NO-BODY-THE-OUTCOME-OF-THE-FIGHT.

## Test Summary
Not run locally (no host job); CI is the verdict. New scenario `test_a_fight_of_skill_blows_teaches_both_bodies.py`: a fight ended by one blow, an orc and a human attacker, each with Power Strike and with a plain blow. Local: mypy, import contracts and code health show nothing blocking.

## Files Changed
src/domains/combat_engagement/learning_outcome.py, src/engine/domain/combat_actions.py, src/engine/domain/skill_actions.py, one new scenario

## Completion Summary
A fight decided by skill blows is remembered by both bodies, as a plain one is.
