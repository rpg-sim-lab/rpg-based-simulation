---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM

## Title
The run records show each body's level and where its XP came from

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 7; src small; layers 1

## Request Summary
Neither the cause record nor the review record holds a level or XP, and the daily batch keeps no event files. So two questions have no answer from a batch: does any body gain a level in 5,000 ticks (TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS), and what carried one goblin from strike 8 to 33 (TCK-20261225-GOBLINS-KILL-TOWNSPEOPLE-IN-CROWDED-FRONTIER-WHERE-THEY-KILLED-NONE-BEFORE). Terms by rpg-planner, 2026-12-25.

## Scope
1. Cause record: `level` on the body row.
2. Cause record: one row when a body's level changes: body, kind, new level, XP so far, tick, attack and strength after it.
3. Cause record: one row per XP grant: body, tick, amount, kind (fight or kill), and per opponent its level, level factor and band factor, read from `ResourceUpdate.xp_grant`. A grant without it is written with source "other"; no guess.
4. Cause record: attack rows hold the level of both bodies.
5. Review record: `level` as a body field, written only on a change. Readers ignore unknown fields, so the schema number stays.
6. A per-tick `EntityUpdate.xp_credits` (a small src change outside observability, added by rpg-planner-ubuntu's conditions of 2026-12-25): the resolver clears the transfers it resolves, so the recorder could not see their terms.

## Out of Scope
- Any change to XP, levels or strength.
- The number of level-ups per world in the batch report: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES.
- Switching the review record on in the daily batch (testing-planner).

## Acceptance Criteria
1. A real-kernel run in which bodies of two kinds gain XP from fights and at least one gains a level writes the rows of items 1 to 4 with the values of the state after the tick.
2. A grant with no combat terms is written with source "other".
3. The state hash is equal with the record on and off.
4. The PR states the size of the added rows for one 5,000-tick world.
5. The PR body carries: "Watch: level and XP rows appear for several kinds. Wrong if: only one kind ever gains a level."

## Related Tickets
- TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS

## Related Docs
- docs/observability/cause_record.md, docs/observability/review_record.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/observability/cause_record.py, src/observability/review_record_rows.py, src/observability/tick_facts.py, src/core/update_models/resources.py (read only)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No simulation state. Record files only; the clock is the tick.

## Problem
No record held a level or where XP came from. The XP terms were not readable at the recorder: the resolver clears the resolved transfers and the evolution phase consumes the reward XP.

## Approach
The resolver notes each accepted transfer's XP on the tick's update (`xp_credits`, the pattern of `fight_blows`: joined on merge, stripped from raw workers, applied to nothing, read only by observability). The cause record sets the credits' sum against what points and level changed by and shows any difference.

## Revert Path
Revert the commit. No state, checkpoint or schema number changes.

## Implementation Notes
One `xp` row per body and tick, with a `credits` list (one entry per grant), so that the rested multiplier is applied to the sum as evolution does it. The rested multiplier and the level cap are mirrored in `src/observability/xp_facts.py` (observability imports no engine module).

## Test Summary
Real kernel in audit mode, record on and off: equal state hash every tick; rows match the state after the tick. Accounting tests: fight and quest in one tick, rested odd sum, level passed, level cap, unexplained change, refused transfer, no dirty mark, worker strip, no reader outside observability. tests/architecture, unit/observability, unit/engine, unit/core, mechanic_scenarios and integration/observability without slow: 5747 passed; the two architecture failures of that run were fixed and those tests pass; two observability tests that failed under host load pass alone.
Size: crowded_frontier seed 42, 500 ticks: 10389 bytes of new rows and fields, about 2.1 KB per 100 ticks; about 104 KB for 5,000 ticks (an estimate).

## Files Changed
src/core/update_models/resources.py, src/core/updates.py, src/engine/economy.py, src/engine/pipeline_phases/trust.py, src/engine/access_audit/declarations.py, src/observability/{cause_record,xp_facts,review_record_rows}.py, docs/observability/{cause,review}_record.md, two test files.

## Completion Summary
Both records hold levels; the cause record says where each XP came from. Not measured: the added size of the review record.
