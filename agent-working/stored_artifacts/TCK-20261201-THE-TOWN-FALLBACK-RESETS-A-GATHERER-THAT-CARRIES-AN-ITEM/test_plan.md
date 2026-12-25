---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM
artifact_type: test_plan
date: 2026-12-25
tags: []
---

# Test plan: the gatherer that lost its progress

Written after the close, 2026-12-25: this ticket was closed inside the #1365 batch with no artifacts folder. This file records what happened; nothing here was written before the work.

- `tests/unit/strategic/test_intelligence_routine_blockers.py::test_a_gatherer_that_carries_an_item_keeps_its_progress_over_a_twentieth_tick`, ticks 240 and 260: red on main's src, green with the change (job q576).
- The ticket's criterion, a test through the real tick on both executor routes, was not met at the close. It was added later in #1352: `tests/mechanic_scenarios/test_a_gatherer_with_goods_keeps_its_progress_through_the_real_tick.py` (local and worker route, each with the old reset staged back as control; job q674).
- The 88 against 44 tick saving is expected, not measured.
