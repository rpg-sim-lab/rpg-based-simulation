---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED

## Title
Re-measure the four corpus scores the caravan road fix moved out of tolerance, then re-anchor or fix each

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Request Summary
Filed by rpg-planner under owner #1045 7417469589 (item 3). The caravan road fix (bandit_road hazard 0 in all 7 worlds, TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION) moves four corpus grade-stability scores out of tolerance. These are executed one-trial reads through the corpus test's own path, main 2dcceb49d (fight-XP included) vs branch 71885a45f (lane B, log bd8c96e4):

| test, pillar | anchor | main | branch |
|---|---|---|---|
| test_urban_political_seed42_200t_social_grade_stability, SOCIAL | 37.305 | 38.975 (in) | 29.285 (out) |
| urban_political seed123 1000t social_economy, ECONOMY | 0.4966 | 0.4778 (in) | 0.3600 (out) |
| frontier_living_world seed123 200t combat_narrative, COMBAT | 0.2308 | 0.2589 (in) | 0.2866 (out) |
| frontier_living_world seed123 200t combat_narrative, NARRATIVE | 1.865 | 2.051 (in) | 2.250 (out) |

The owner ruled them known reds (kind broken) to 2026-12-31, owned by this ticket; testing-planner adds the entries. For urban s42 200t, contract events fall about 25% (offers 130 to 96, milestones 183 to 138); why the road change lowers urban contract volume is not traced.

## Scope
1. After the caravan PR lands, run the urban re-measure (owner 7407915414 / 7410095274 item 5) and trace the urban contract-volume drop (which bodies stop offering or accepting, and why).
2. Per test: re-anchor (its own owner ask with numbers) or fix the cause, and remove the known-red entry.

## Out of Scope
The fight-XP-caused urban s42 1000t SOCIAL red (TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED). Reds already on main.

## Acceptance Criteria
1. Each of the 4 is either re-anchored under an owner answer, or green from a fix.
2. Its known-red entry is removed before 2026-12-31.
3. The urban contract-volume drop is explained by an executed read.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET; TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED.

## Related Docs
tests/unit/worldassembly/test_corpus_diversity.py (anchors); tools/test_architecture/slow_known_reds.yaml.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses).

## Related Code Areas
src/simulation_quality/; src/social/; data/worlds/*

## Assumptions / Open Questions
Whether the drop is the surviving caravan escorts changing who fights and recruits, or something else.

## Durable state, lifecycle and clocks
None.

## Problem
Four corpus scores move out of tolerance after an approved world change; two causes are untraced.

## Approach
Re-measure, trace, then re-anchor or fix per test under owner asks.

## Revert Path
Revert the anchor or fix PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
