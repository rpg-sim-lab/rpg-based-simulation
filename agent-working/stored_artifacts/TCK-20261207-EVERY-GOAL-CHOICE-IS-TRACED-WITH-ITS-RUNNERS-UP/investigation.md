---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
artifact_type: investigation
tags: []
---
# Investigation: what the goal choice trace has to cover and where it can hook in
Written by rpg-implementer-3 on 2026-12-07, before any code, by reading origin/main 40f51a393 (inspected; nothing was run). Companion: plan.md, test_plan.md. The first read (A4 coverage) is /mnt/data2/rpg-measure/cognition_part_a/read1_a4_decision_trace.md (sha256 d3411fe3).

## What exists
- `decision_trace.jsonl` is written only from `AdventureGoalScorer.score` (src/ai/goals/adventure_scorer.py:184-188): adventure route options for adventure-eligible bodies. Its "goal_id"/runner-ups are RouteFamily values, not goal kinds.
- The mode/flag: `OBS_DECISION_TRACE`, true in all modes except OFF (src/observability/config.py:49, 68-182, 208-225, 280-281). The writer is created in `Kernel.__init__` when the mode is not OFF (src/engine/kernel.py:270, 283-288) and closed at shutdown (kernel.py:1176-1181).
- The writer is an enqueue only (hot-path safety contract section 3; guard: tests/architecture/test_decision_trace_hot_path_no_io.py); an own drain worker writes the file and the tick index. The run-scoped slot is a dependency-free module (src/observability/active_decision_trace.py) so OFF-mode processes do not import the cognition package (guard: tests/unit/observability/test_active_decision_trace_isolation.py).

## The gap (the tier-5 competition)
`StrategicIntelligenceSystem.evaluate_strategic_intent` (src/systems/strategic_systems/intelligence.py:978) reaches the goal competition at step 4:
- `GoalRegistry.get_all_scores(entity, state)` (:1260, src/ai/goals/base.py:76-81): one `GoalScore` per registered kind (GoalKind has 14 members, src/core/strategic.py:162-197; which are registered at run time was not counted);
- a due committed intention is injected as one more candidate (:1267-1292);
- routine and role boosts (:1295-1300), leadership influence (:1303), score modifiers (:1305), sort by (-utility, kind) (:1306);
- the winner is the first with utility >= 20.0 and a target id or position (:1308-1313);
- a logger.debug line records chosen/rejected (:1315-1323) and is the only trace today. Note the f-string and the rejected list are built whether or not DEBUG is on (pre-existing cost, not changed by this ticket).
After the winner the code does more (live-record routing :1326-1330; the ADVENTURE_ROUTE branch :1332-; capacity gate; `evaluate_project_switch` against the current project (:1511); the result can be "not adopted"). So "winner of the sort" is not always "what the body now pursues".

Callers: the strategic phase through `evaluate_strategic_intent_with_expiry` (:473, :929-948) and the tick pass (:692). Whether both can fire for one entity in one tick is not established by this read; the plan treats it as a risk with a test.

## The defect to fix in the same ticket (adventure writer)
`DecisionTraceWriter.write_trace` sorts all scored options, blocked ones included, by score and calls rank 1 the winner / `selected: true` (src/observability/cognition/decision_trace_writer.py:101-132). `AdventureDecisionService.decide` picks the best **valid** option (blockers empty), sorted by (score, confidence, expected_benefit), and falls back to DEFER_WITH_REASON when all are blocked (src/domains/adventure/service.py:108-141). They differ whenever a blocked option outscores every valid one, or the tie-break is not by score alone, or everything is blocked (the trace then names a blocked option as selected while the scorer returns DEFER). I have not measured how often; a unit test with a constructed case shows it (test_plan T7).

## Constraints that shape the design
- Report-only, off by default; no scoring change; no durable state (the trace is an artifact file per run).
- No RNG and no state mutation in the hook; no file I/O on the hot path (guards above).
- Determinism: the record must be built from values the evaluation already computed (locals), in the evaluation's own order; the file order must follow evaluation order (the existing determinism test pins this for the old trace: tests/integration/observability/test_decision_trace_determinism.py).
- Complexity ceilings and the code-health gate apply to intelligence.py and kernel.py: the hook is one call line at each site; the work sits in a new module.
- Owner 11-30: no engine optimisation; cost is reported as a flag.

## Not read / open
How many kinds are registered in a gate world run; how often two evaluations fall in one entity-tick; per-record size and trace volume in a gate world (estimate in plan.md, unmeasured); whether `ScoreModifierSystem.apply_modifiers` can add or drop candidates (affects the base-vs-final join).
