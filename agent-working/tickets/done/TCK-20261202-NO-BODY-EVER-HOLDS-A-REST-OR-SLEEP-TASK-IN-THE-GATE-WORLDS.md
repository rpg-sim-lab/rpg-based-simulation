---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261202-NO-BODY-EVER-HOLDS-A-REST-OR-SLEEP-TASK-IN-THE-GATE-WORLDS
phase: done
date: 2026-12-02
tags: []
---

# TCK-20261202-NO-BODY-EVER-HOLDS-A-REST-OR-SLEEP-TASK-IN-THE-GATE-WORLDS

## Title
No body ever holds a REST or SLEEP task in the gate worlds

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-02, from rpg-designer's read of the XP-refill own job (drafts/rpg-designer-xp-refill-full-run-read-and-owner-ask.md 671eb043; executed by lane C under S9 #1045 7335558017, reader /mnt/data2/rpg-measure/refill_kit/full/reader.out 30633b3b; 3 gate worlds, s42, 5000 ticks, main 8402940ff).
- resting_body_ticks (task work_kind REST or SLEEP) was 0 in all 6 runs, while HOLD body-ticks were 4,114 to 9,750 per world, and exhaustion events 90 to 276.
- So either rest is never chosen as a task, or it runs under another work_kind (sleep collapse, a held rest). It needs one look before any rest or fatigue read leans on it.
- The count to confirm it: work_kind histograms per tick for bodies below their exhaustion threshold.

## Scope
1. Confirm by one read-only count under its own S9. Nothing is inferred from the own job's counters alone.
2. If confirmed: rpg-designer reads the cause, and it becomes a fix ticket or an owner question (RPG core: levelling, rest and fatigue).

## Out of Scope
- Balance values without the owner.

## Acceptance Criteria
- The count is executed and recorded, and a cause or an owner question follows.

## Related Tickets
- TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA (where it was seen)
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/refill_kit/full/

## Related Code Areas
- src/engine/evolution.py, src/engine/apply.py, src/ai/goals (rest and sleep choice)

## Assumptions / Open Questions
- Not confirmed: it is read from own-job counters that weren't built for this question.

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Problem
A core RPG loop may not be reached in the gate worlds.

## Approach
Count first, then read the cause.

## Revert Path
No code yet.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
Closed on 2026-12-28 without a further build (rpg-planner). Later work shows the count of 0 did not mean "nobody sleeps": other tickets trace bodies holding SLEEP, #1463 made awake rest work and awake_rest_ledger / sleep_ledger record it. The count this ticket asks for was never run. Counted on 2026-12-28 from the daily run 52174106328 (main e674c1aae): every world's metrics hold sleeps started (79 to 335 per run), so sleep is held and recorded. Left over: Check if wanted: rests and sleeps above 0 in a daily batch after #1463. No code was written and no test was run for this closing.

## Disposition
STALE-PREMISE

## Disposition Rationale
Bodies do hold sleep: 79 to 335 sleeps started per run of the daily batch. Details in the Completion Summary. Tickets and code read on main 2ce92d372; nothing was run.
