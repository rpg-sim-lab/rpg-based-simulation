---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261204-BANDITS-RETURN-THROUGH-THEIR-OWN-ORIGINS
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-BANDITS-RETURN-THROUGH-THEIR-OWN-ORIGINS

## Title
Bandits return to the world through their own origins (turning to banditry, arrivals on the road), not respawn timers

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Filed by rpg-planner per the owner's order (#1045 7407915414): replenishment through origins comes later. Today nothing adds bandits after the start, so once the 4 bandit scouts die, a world's bandit pool is empty for good (lane B's urban read). rpg-designer's fight-supply note: opponents return through their own origins, with no respawn timer.

## Scope
A design read for how bandits enter the world (people turning to banditry under pressure; no arrivals from beyond the map, owner 2026-12-27, #1093 8124563468), then a plan.

## Out of Scope
Respawn timers (ruled out). Road motives (their own ticket).

## Acceptance Criteria
1. A design read names the origins and their triggers.
2. A plan with a measured works/doesn't signal.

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
