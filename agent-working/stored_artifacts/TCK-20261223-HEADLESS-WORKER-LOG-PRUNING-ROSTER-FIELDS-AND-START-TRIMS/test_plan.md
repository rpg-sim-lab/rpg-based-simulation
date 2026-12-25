---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS
artifact_type: test_plan
date: 2026-12-25
tags: [process-improvement, agent-monitoring]
---

# Test plan

All with temporary state roots, no real run data.

1. Prune: lists without `--apply`; removes logs but keeps run.json and report.json; leaves an open, a stalled, an orphaned, a too-young and an unreadable run alone; skips another planner's run; refuses with `HEADLESS_RUN_ID`; does not follow a symlink; second call writes no line.
2. Validator: one case per `bad-field` reason; the real roster still has no finding; generated cards unchanged.
3. SessionStart: worker text holds the card and no handover text; a refused lease still shows; an unknown run id gives the full text; interactive text identical to before.
4. `wait --through-quiet` passes a stalled run and returns when it ends; without the flag it returns 3 as today.
5. Pack: rule text; plan in either folder, both folders, none.

Files: the existing headless, roster and session start tests in tests/tools, plus new ones beside them, and `tests/tools/test_agent_working_paths_guard.py`.
