---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CONTEXT-STARTUP-INVENTORY
artifact_type: plan
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

Written at close (2026-12-22), from the ticket and the diff; no such file existed while the work was done.

# Plan

1. `tools/agent-monitoring/startup_inventory.py`: stream each main transcript; per role print first-turn tokens, bytes per source split project/user/platform, and hook injections per day.
2. Fixture-transcript tests in `tests/tools/test_startup_inventory.py`.
3. One 7-day run recorded in the ticket. Report-only.
