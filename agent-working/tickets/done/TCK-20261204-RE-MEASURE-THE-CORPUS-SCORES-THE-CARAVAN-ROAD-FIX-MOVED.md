---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
phase: done
date: 2026-12-04
tags: []
---

# TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED

## Title
Re-measure the four corpus scores the caravan road fix moved out of tolerance, then re-anchor or fix each

## Status
DONE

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
   - 2026-12-09 (owner U7, #1045 7551489695; bundle 7551144470 + 7551153815): three of them are re-anchored to the S2a head's values on branch m1-known-places-carcass-usability, and their slow_known_reds.yaml entries are removed in the S2a PR #1087 (opened 2026-12-09, head 0eeb228c4). The three are test_urban_political_seed123_1000t_social_economy_grade_stability, test_urban_political_seed42_200t_social_grade_stability and test_frontier_living_world_seed123_200t_combat_narrative_grade_stability.
   - Risk named by testing-planner: urban s123 1000t SOCIAL is seed-sensitive (in band on 2 of 8 offsets in AC2). If a scheduled slow run flips it before testing's AC5 lands, it is an unowned red; it is triaged to testing's AC5, which re-anchors it second, to the 8-seed mean.
2. Its known-red entry is removed before 2026-12-31.
3. The urban contract-volume drop is recorded as observed (the r5 table under Implementation Notes, by body, executed); its cause is not attributed and no trace is wanted (u24 rpg-planner, #1045 7453327418: recruit-contract volume is economy and social depth, outside the RPG-core-first order, and urban s42 200t passes at the escorts head 4b2170703). If the drop shows up again on a later main, a new ticket is filed.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET; TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED.

## Related Docs
tests/unit/worldassembly/test_corpus_diversity.py (anchors); tools/test_architecture/slow_known_reds.yaml.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses).

## Related Code Areas
src/simulation_quality/; src/social/; data/worlds/*

## Assumptions / Open Questions
Whether the drop is the surviving caravan escorts changing who fights and recruits, or something else: not attributed, and no trace is wanted (#1045 7453327418). The ticket stays open, holding its 2 known-red entries (urban s42 200t SOCIAL, frontier_living_world s123 200t COMBAT/NARRATIVE), until a multi-trial read from TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES or until 2026-12-31. Both tests PASS at the escorts head 4b2170703 on one trial; a single-trial pass is not a retirement (#1045 7453327418).

## Durable state, lifecycle and clocks
None.

## Problem
Four corpus scores move out of tolerance after an approved world change; two causes are untraced.

## Approach
Re-measure, trace, then re-anchor or fix per test under owner asks.

## Revert Path
Revert the anchor or fix PR.

## Implementation Notes
Executed read, observed, cause not attributed (corpus pass r5, GO #1045 7452760467, seal /data/vboxuser/corpus-attribution/r5/out/SHA256SUMS sha256 ddce215ba1eef2039bd9cd1f0e9185c7148d0df82754f9a7188ef4e0f05aa628; the table is contract_volume.md in that folder, sha256 f2bb9b23d4ee62dc1d1cadd28576494fa5d8994dc641affbf3c81925335a763c). urban_political seed 42, 200 ticks, the same 30 bodies in both trees (shared ids 30, none only in one, none whose role or class differ), PRE = 096cd7414 (main before #1068) against T = 4f6acf795 (src, data and config equal to d9e144669, main after #1068):

| event type | PRE | T | change |
|---|---|---|---|
| contract_offer_created | 130 | 96 | -34 |
| contract_offer_accepted | 73 | 56 | -17 |
| contract_milestone_completed | 183 | 138 | -45 |
| contract_completed | 46 | 45 | -1 |
| contract_expired_offer | 50 | 37 | -13 |
| contract_lapsed | 0 | 0 | +0 |

All contracts are of kind recruit (offers 130/96, accepts 73/56, milestones 183/138, completed 46/45, expired 50/37 PRE/T). By body (offers + accepts + milestones): 17 bodies lose volume, 6 gain, 0 unchanged, net -96. The largest fall is entity 21 (a WARRIOR: offers 30 -> 3, accepts 25 -> 1, milestones 68 -> 3, delta -116), then entity 20 (-29); the largest gains are entities 19, 30 and 18 (+43, +39, +34). The full per-body table (25 rows) is in contract_volume.md. This names no cause: an event's entity_id is the body the event is logged on, the other party of a contract is not in the payload, and the table shows no body timeline that states a cause.

At the escorts head 4b2170703 (gate re-run, GO #1045 7452941874, seal /data/vboxuser/gate-rerun/out/SHA256SUMS sha256 caafc350436153e911853e881fd8a6d9b4f4996bf2e584c2117aa287616d2555), the urban s42 200t SOCIAL test (test_urban_political_seed42_200t_social_grade_stability) passes on its one trial (it failed at d9e144669 with SOCIAL 29.29 vs anchor 37.3). One trial per arm: this is not a retirement.

- 2026-12-10 (rpg-planner): test_frontier_living_world_seed123_200t_combat_narrative_grade_stability's COMBAT anchor moves a second time, 0.3333 (S2a, #1087) to 0.3473, the 8-offset mean on main cbe8613c4 (B on all 8), in testing's AC5 branch fe4d7b947 (packet #1045 7577488028, AC6 review OK 7577506486). Its grade is unchanged.
- 2026-12-13 (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): the grade anchors of all 81 keys were re-measured on f2c89cdaf. The grade anchors now hold today's values. Closing this ticket is rpg-planner's call.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
STALE-PREMISE

## Disposition Rationale
The score tests it re-measures were deleted with their known-red entries in PR #1344 (commit 0fc9a4713; #1093 8052442722).

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED: close, retired
```
