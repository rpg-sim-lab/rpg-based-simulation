---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN
artifact_type: test_plan
tags: [testing, determinism]
---

# Test plan (draft for testing-planner)

## Proof Plan
- level: pytest at `-n 1`, one process per probe or bisect step; host runs only under an S9 and rpg's GO.
- proof kind: named-prediction probes first, then a bisect that names the smallest prefix (or the single file) that makes each failure appear.
- oracle source: the pinned fixtures and assertions as they are. They are never re-pinned or weakened.
- expected effect: the cause of each failure named with bisect evidence; after the fix the 447-order passes both failures' tests, and each passes alone.
- selected commands: run_stage1_probe.sh (5 probes) then run_stage2_bisect.sh (halving, only if stage 1 does not name the cause).

## Outcome (written at close, 2026-12-10)
Proof job 1 (12 steps) all green; AC2 job: 0 reds in the extractor file and tests/agent_orchestration in the 447 order, 46 of the 47 reds of 12-08 gone, 1 red left that is this branch's REGISTRY (fixed by the close regeneration). Detail: the parent ticket's run record.
