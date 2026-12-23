---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET

## Title
If urban still goes quiet after the caravan-guard fix, bandits rob road traffic and the town defends its road against a known threat

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner per the owner's order (#1045 7407915414, option (a)). Urban's fights end by separation: a bandit that stays on bandit_road after its first fight idles 44-72 tiles from anyone, and nobody comes within 20 tiles (lane B, spy_read b1fe04a1). Step 1 is gated on the caravan-guard fix: re-measure urban's fight supply (rpg-designer's S1/S2 measures) after it lands. Only if urban still goes quiet, add two motives (code): bandits seek road traffic to rob, and the town defends its road against a known threat. The defence would produce the PATROLLING project that GUARD's routine boost already reads, which nothing creates today. No fixed-timer patrols.

## Scope
1. After the caravan-guard fix lands: re-measure urban fight supply (S1 survived fights per run quarter, S2 the opponent pool by origin) on the gate cells, under its own S9.
2. Only if urban still goes quiet: a design read, then the two motives, measured.

## Out of Scope
More initial bandits (owner: not). Replenishment through origins (its own ticket). Town conflict (a separate design track).

## Acceptance Criteria
1. Urban fight supply re-measured after the caravan-guard fix, with executed evidence.
2. If motives are added: fights occur in every run quarter in urban, without timers or role- or kind-keyed rules.

## Related Tickets
TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3 (the cause); TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK.

## Related Docs
.claude/handover/drafts/rpg-designer-fight-supply-design-note.md (d435d9db); .claude/handover/drafts/rpg-designer-urban-fight-supply-options-read.md (1bcc8c77).

## Related Stored Artifacts
The urban fight-count investigation (rpg-urban-fight-count 134f8fca; outputs i1_timeline d4ce1412, spy_read b1fe04a1).

## Related Code Areas
src/ai/ (goals and routines); src/world/raid.py (retired raids); RoutineService.get_role_utility_boost (PATROLLING, currently never produced); data/worlds/*

## Assumptions / Open Questions
Owner order, #1045 7407915414: caravan-guard fix first, re-measure urban, then motives if still quiet; replenishment later; not more initial bandits. Must follow rpg-designer's rules: motives, not timers; nothing keyed to a role or kind name.

2026-12-23 (rpg-designer's counts, from existing q238 files `/mnt/data2/rpg-measure/power-bands/out_killers_v1/hk/cells_head`; frontier_living_world s42 + s123, 7,200 ticks, head 027644557; not re-counted by rpg-planner): bandits killed 27 people (19 town_council, 8 merchant_league) and struck first in 21. In 14 of the 21 the bandit had grown to true band 2 and mostly hit healthy townspeople. The other 7 were at band 1: 3 healthy merchants, 3 worn townspeople, 1 healthy townsperson at a tie (s123, 17 > 21, t43, unexplained). Limits: one world, two seeds, deaths only, 600-tick look-back. Ruling: a fresh lone bandit normally does not attack a healthy worker or guard (its power ties theirs, and a tie is "cannot"); that is intended. Rob the weak, grow, then raid. No change to bandit stats or band cuts. Group raiding belongs to town defence step B.

## Durable state, lifecycle and clocks
To be planned; any new goal or project state needs a typed model.

## Problem
See Request Summary.

## Approach
Design read first, then plan, then a measured change with a works/doesn't signal.

## Revert Path
Planned per change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
