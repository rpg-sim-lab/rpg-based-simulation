---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-A-PARTY-FOLLOWER-HOLDS-ITS-LEADERS-OBJECTIVE-FOR-ALMOST-THE-WHOLE-RUN
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-A-PARTY-FOLLOWER-HOLDS-ITS-LEADERS-OBJECTIVE-FOR-ALMOST-THE-WHOLE-RUN

## Title
A party follower holds its leader's objective for almost the whole run

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Probe 4 (`/mnt/data2/rpg-measure/three-view-kit/a2_quest4/probe4.out`, S9 7481131344, executed on the FLW s42 5000-tick equality base) shows two kinds of held project:
- Body 40 holds the project kind "investigate" from tick 60 to the end of the run, 4,939 ticks, while alive.
- Body 6 holds "reach_location" for 30 ticks.
rpg-designer traced the path (inspected): party sync makes a follower hold its leader's current objective kind as its project kind (party.py:69-77 GoalScore with metadata party_sync; intelligence.py:1464-1475 ProjectState(kind=...)). That also hides the leader's motive. This ticket asks whether body 40's 4,939 ticks are a follower stuck on a stale objective, or a real long contract.

## Scope
- Investigate first, read-only: is body 40 in an active recruitment contract or group the whole time; what is its leader doing; does the leader's objective change while body 40's does not.
- Then fix it if it is stale, through the authoritative path, with a test. Typing the follower's project as party-follow, with the leader's motive kept, is in scope if rpg-designer agrees.

## Out of Scope
Guild quests (TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT).

## Acceptance Criteria
- The investigation states whether the hold is stale or valid, with evidence.
- If it is stale: a fix plus a test that a follower drops or updates the synced objective when the leader's objective changes or the contract ends.

## Related Tickets
TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE

## Related Docs
docs/mechanics/07_social_political_dynamics.md (party coordination); docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
probe4.out; #1045 7481096183

## Related Code Areas
src/ (party.py party sync, intelligence.py:1464-1475)

## Assumptions / Open Questions
This is RPG logic, so it waits for its place in the cognition order. Not dispatched.

## Durable state, lifecycle and clocks
ProjectState created by party sync: the lifecycle tie to the contract or group is to be checked.

## Problem
One body holds a synced objective for 99% of its life. That may be a stale party sync.

## Approach
Read the replay plus the code first, then fix if needed.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
