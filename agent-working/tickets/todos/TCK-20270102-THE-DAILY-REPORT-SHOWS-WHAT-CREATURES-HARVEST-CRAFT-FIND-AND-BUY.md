---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-HARVEST-CRAFT-FIND-AND-BUY
phase: open
date: 2027-01-02
tags: [testing, observability]
---

# TCK-20270102-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-HARVEST-CRAFT-FIND-AND-BUY

## Title
The daily report shows what creatures harvest, craft, find and buy

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 6; src none; layers 1

## Request Summary
Source: owner decision rpg-private#2 8298051562; definitions by rpg-designer. Status: open; waits for the item and amount in the harvest and craft events, which rpg-planner adds. Second half of the block "Exploring and making" in the daily world report.

## Scope
- Per day, for all worlds and per kind, by item or material: pieces harvested, crafted, found (from corpses or the ground) and bought.
- One line under it: materials and items that nobody harvested, crafted, found or bought in the whole batch.

## Out of Scope
- A score, a limit or a red result. The missing fields in the game's events (rpg-planner).

## Acceptance Criteria
- Pieces are counted, not events, wherever the record holds the amount; where it does not, the table says so.
- A test shows that an item that appears in no event is listed as untouched, and one that appears once is not.
- A run without the fields leaves the table out and breaks nothing.

## Related Tickets
- TCK-20270102-THE-DAILY-REPORT-SHOWS-HOW-MUCH-LAND-CREATURES-DISCOVER (first half)

## Related Docs
- docs/observability/review_record.md

## Related Stored Artifacts
None yet; standard tier: plan, investigation and test plan are written when work starts.

## Related Code Areas
- tools/test_architecture/ (the nightly_batch and daily_report modules)

## Assumptions / Open Questions
- Waits for rpg-planner: harvest and craft events without item and amount. Which record shows an item picked up from a corpse or the ground is open: the cause record lists only food there.

## Durable state, lifecycle and clocks
None in the game. The run summary that the daily batch uploads gains one block; older summaries do not have it.

## Problem
Nobody sees which materials and items the creatures never use.

## Approach
Collect per item while the batch runs, because the uploaded runs keep only how often each event happened (7,632 harvests, 296 shop deals and no craft in batch 53211483095), not which item it was.

## Revert Path
Revert the commit. The report then leaves the block out; no game state or stored run depends on it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
