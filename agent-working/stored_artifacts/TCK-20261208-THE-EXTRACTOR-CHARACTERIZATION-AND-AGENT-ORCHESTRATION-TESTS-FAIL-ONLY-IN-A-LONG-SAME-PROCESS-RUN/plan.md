---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN
artifact_type: plan
tags: [testing, determinism]
---

# Plan (draft for testing-planner; no run yet)
See the investigation for the static reading. Stages:
1. Stage 1, five short probes, about 6 to 9 min, one script, one S9: agent file alone (predict fail), agent dir (predict pass), env pair (test_simq_long_run_observation then the corpus test; predict LIGHT -> NORMAL), kernel pair, control (alone; predict pass).
2. Stage 2, only if stage 1 does not name the cause: an ordered-prefix halving bisect over the 343 files before the extractor file (<= 9 steps, each a recorded command in one script with its own .out). Steps are the file list cut at position k followed by the target test id, so only the prefix is imported (no re-collection of the 447). A restricted candidate subset (files that touch os.environ or mode) is tried first, and a full halving follows if that subset does not reproduce.
3. Fix per cause, with the owner of the code asked first: a collection-setup fix for agent_orchestration (a conftest in tests/agent_orchestration that puts tools/ on sys.path, or an import by the tools. path); for a polluting write, the writer restores or scopes the variable (src and tools code go to rpg-planner first), plus a guard.
4. AC2: one 447-file `-n 1` run on the fix head (about 20 min), each of the two failures passing alone and in order.
5. AC3 guard if shared state: an autouse fixture (tests/conftest.py) that snapshots SIM_OBS_MODE and RPG_OBS_MODE and the ObservabilityConfig overrides before each test and fails the test that leaves them changed, by name. This turns a silent order dependence into a named failure.
Cost: stage 1 about 9 min; stage 2 at most 9 halving steps of 3 to 10 min (a prefix step runs only its files); AC2 about 20 min; hence 5 to 8 host runs as estimated.

## What landed (written at close, 2026-12-10)
Stage 1 (5 probes) and stage 1b (8 pairs plus an in-process probe) named the extractor cause (tools/entity_lifecycle_score.py setting SIM_OBS_MODE and never restoring it) and showed the agent_orchestration case to be selection dependence. Stage 2 (the prefix halving bisect) was not needed. The fixes went in as two reviewed patches (rpg-planner on the tool; agent-working-planner-u24 on the imports), one commit each. The AC3 environment guard in tests/conftest.py was not built: the restore tests are the guard. AC2 ran as one 447-file process: 0 reds in the two case files.
