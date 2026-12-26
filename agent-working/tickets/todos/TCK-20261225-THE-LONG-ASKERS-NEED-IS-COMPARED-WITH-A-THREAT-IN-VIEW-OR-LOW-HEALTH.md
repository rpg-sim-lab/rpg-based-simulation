---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-LONG-ASKERS-NEED-IS-COMPARED-WITH-A-THREAT-IN-VIEW-OR-LOW-HEALTH
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-LONG-ASKERS-NEED-IS-COMPARED-WITH-A-THREAT-IN-VIEW-OR-LOW-HEALTH

## Title
The long askers' combat support need, compared with a threat in view or low health

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 1; src none; layers 1

## Request Summary
rpg-designer's follow-up to the blocker count of 2026-12-25: find out whether the two bodies that asked longest still had a reason to.

## Scope
crowded_frontier, seed 42, bodies 21 and 18: ticks with the combat support need against ticks with a threat in view or health under 30 %. Measurement only.

## Out of Scope
Any code or need-level change; asks per body.

## Acceptance Criteria
The two tick counts per body are reported to rpg-planner. If most ticks have neither a threat nor low health, the need is stale and rpg-designer rules again.

## Related Tickets
TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH (starts after its partner PR)
overlap scan: 2 hits, none duplicate (one is about a blocked service door, one about a retreat path; neither compares a need with its cause)

## Related Docs
None.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH/

## Related Code Areas
src/domains/cooperation/evaluators.py (HelpNeedEvaluator)

## Assumptions / Open Questions
The count of 2026-12-25 (main e5ba1823e): body 21 wrote 563 partner blockers in ticks 180-837 and died at 838; body 18 wrote 289 in ticks 4-660 and lived.

## Durable state, lifecycle and clocks
None.

## Problem
A need that stands for hundreds of ticks may have outlived its cause.

## Approach
One measured run of the named world and seed.

## Revert Path
Nothing to revert.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
