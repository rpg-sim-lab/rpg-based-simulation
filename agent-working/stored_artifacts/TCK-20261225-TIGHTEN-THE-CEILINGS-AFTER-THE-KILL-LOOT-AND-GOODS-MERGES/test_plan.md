---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES
artifact_type: test_plan
phase: done
date: 2026-12-25
tags: []
---

# Test plan — TCK-20261225-TIGHTEN-THE-CEILINGS-AFTER-THE-KILL-LOOT-AND-GOODS-MERGES

Route R3 asks for this file. Written at close, from the run as it was made.

| Check | Expected | Result |
|---|---|---|
| Rows added or raised | none | none (18 lowered, 9 removed) |
| Held rows differing from main | none | none |
| `codebase.health check` on the tree | OK | OK; 2 new and 2 worse jscpd rows, report-only, also on main |
| `check` on each open src/ PR merged with the head | OK, no conflict | OK, no conflict |
