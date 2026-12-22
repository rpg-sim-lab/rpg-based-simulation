---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Test plan

Written at close, from what was done; it was not a plan read before the code.

- `tests/tools/test_hook_advisories_once.py`: same value, changed value, new session, another session's sentinel, broken and corrupt sentinel, rows and suppressed counts, long values, sweep, the close-week line end to end, and the background guard unchanged.
- Existing retro, disk, post-tool and guard tests.
