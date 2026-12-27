---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS
artifact_type: investigation
date: 2026-12-27
tags: [testing, observability]
---

# Investigation

- Collapses (`body_collapsed`) and level-ups (`level_up`) are already counted per run in the summary's `events`.
- Living time per run is already in `activity["ticks"]`, also in batches from before this change, so "last" works on the first day.
- Gold, position, lodging and people of every body are in the review record on every tick; the inns are in its header as they stood at the start.
- The game charges `REST_PRICE_GOLD` (10) for a bed. The content row `inn_service` says 15 and is not what is charged, so the tool reads the first.
- Counted by testing-planner on two batches (2026-12-27), day 3, both seeds: all four sides of the inn held went from 0% to 100% in `hero_guild_routing` and `generated_frontier_3_42`; collapses rose from 5,654 to 12,031.
