---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
artifact_type: plan
tags: []
---
# Plan: a durable goal-choice trace (report-only, off by default)
Written by rpg-implementer-3 on 2026-12-07 before any code. Authority: owner #1045 7471392508 / 7471418804; lead plan OK 7471427457; dispatch from rpg-planner 2026-12-07. Branch goal-choice-trace-with-runners-up off origin/main 40f51a393. This plan is for review by rpg-planner before code.

## 1. The record (typed)
A frozen dataclass `GoalChoiceRecord` (new module `src/observability/cognition/goal_choice_trace.py`), schema_version 1, one per goal competition:
- `tick`, `entity_id`;
- `floor` (20.0, read from the same constant the code uses, not copied);
- `winner`: `{kind, utility, target_id, has_position}` or null when no candidate qualified;
- `candidates`: every kind with utility > 0 after modifiers, sorted exactly as the competition sorts (-utility, kind); each `{kind, utility, base_utility, rank, target_id, has_position, outcome}` where `outcome` is a typed enum: `winner`, `lower_rank`, `below_floor`, `no_target`, and `from_committed_intention` is a boolean;
- `n_zero_utility`: the count of registered kinds scored 0 (so a reader can tell "absent" from "scored zero" without 14 rows each).
`base_utility` = the scorer's own utility before routine/role/leadership/modifier changes (joined by kind from the list at :1260 plus the committed-intention injection; null when there is no 1:1 match). The record holds numbers and enum values only; no free-text reasons.

## 2. Where it hooks in
One call in `evaluate_strategic_intent` right after the winner is chosen (intelligence.py:1313), before the debug line: `record_goal_choice(entity.id, state.tick, base_scores, modified_scores, best_candidate)`. The helper lives in a dependency-free module `src/core/active_goal_choice_trace.py` (same pattern as active_decision_trace.py): it reads a module slot, and returns at once when the slot is empty. With the trace off the cost is one global read and a None test. With it on, the helper builds the record from the lists the function already holds (read-only), and enqueues it.
No change to the scoring, the sort, the winner rule, or anything after :1313. The `base_scores` snapshot is the list returned at :1260 plus the injection, kept as a local reference (no copy unless the trace is on).

## 3. The switch (default OFF)
New flag `OBS_GOAL_CHOICE_TRACE` in `ObservabilityConfig` (accessor `is_goal_choice_trace_enabled`). It has **no entry in any mode mapping**, so every mode, including DEBUG and CERTIFICATION, resolves to False (get_flag falls back to False, config.py:225). It turns on by the env var `OBS_GOAL_CHOICE_TRACE=1` (also the `SIM_` / `RPG_` prefixes, config.py:217) or `set_flag_override`. The Kernel creates the writer only when the mode is not OFF **and** the flag is on (next to kernel.py:283-288) and clears the slot at shutdown (next to :1176-1181). A run that never sets the flag creates no writer, no thread, no file.

## 4. The writer and the file A1 reads
`GoalChoiceTraceWriter` in the same pattern as `DecisionTraceWriter`: `write_record` is an enqueue onto an own `BoundedObservabilityQueue`; an own `QueueDrainWorker` writes `data/runs/{run_id}/goal_choice_trace.jsonl`, one JSON object per line, keys sorted, floats rounded to 4 places, ticks ascending, entities in evaluation order. At close it drains the queue and writes `goal_choice_trace_summary.json`: `{schema_version, records_written, records_dropped, kinds_seen}`, so A1 can tell a complete trace from one that lost entries under queue pressure (the old trace loses them silently; INFO severity is hard-coded, so overflow drops the new entry). No tick index in v1 (A1 reads sequentially; an index is an open question). Volume: unmeasured. A rough estimate, labelled as such, is 200-400 bytes per record with only positive-utility kinds, so a 5000-tick gate world with a few dozen evaluated bodies is of the order of 10^5 records and tens of MB; the real number comes from a measured run under an S9. Optional narrowing, only if the measurement says so: an env filter `OBS_GOAL_CHOICE_TRACE_ENTITIES=1,2,3`.

## 5. The adventure writer defect (same ticket)
`AdventureGoalScorer.score` already holds `result.selected` and the blocker information. Change `DecisionTraceWriter.write_trace(entity_id, tick, scored_routes, selected=None)`: when `selected` is given, `source_goal_score` and `selected: true` follow the real decision (a DEFER_WITH_REASON fallback means no route is `selected`); blocked options are flagged `blocked: true` and are excluded from `runner_up_scores`; the order of `routes` is the winner first, then the valid options by score, then the blocked ones. `selected=None` keeps today's behaviour for any other caller (the unit tests construct options directly). Contract doc `docs/observability/decision_trace_contract.md` gets the new field and the semantics, with the old "winner = highest score" line replaced. This is a schema addition (`blocked`) and a semantics fix; consumers: `src/api/presenters/decisions.py`, `entity_inspector.py` (cache of goal scores): both read the same lists, which now omit blocked options from runner-ups. I will check those two readers and their tests before the change.

## 6. Files
New: `src/observability/cognition/goal_choice_trace.py` (record, enum), `src/observability/cognition/goal_choice_trace_writer.py`, `src/core/active_goal_choice_trace.py`, `docs/observability/goal_choice_trace_contract.md`, tests (see test_plan.md).
Changed: `src/systems/strategic_systems/intelligence.py` (one call), `src/observability/config.py` (flag + accessor), `src/engine/kernel.py` (create, set slot, close), `src/ai/goals/adventure_scorer.py` and `src/observability/cognition/decision_trace_writer.py` (defect), `docs/observability/decision_trace_contract.md`, the parity ledger entry for INFRA-211 if it states the old winner rule (to check), tests of the old trace that assert the old winner rule.

## 7. Cost (a flag, not a fix)
Off: one global read per evaluation. On: per evaluation, one list of at most 14 small rows built from existing locals plus one enqueue; file writes are on the drain thread. Measured cost comes from the twin run (test_plan T9), reported as a flag per owner 11-30. The pre-existing f-string at :1319 is built on every evaluation today and stays as is.

## 8. Risks
- Two evaluations in one entity-tick (the strategic phase path and the tick pass): the record could be written twice. T8 asserts what happens; if it does, a `call_site` field or a de-dup by (tick, entity) is added.
- Queue overflow drops entries: covered by the summary file and a test that sets a tiny queue.
- Complexity ceilings on intelligence.py and kernel.py: one call line and a small block; the code-health gate is run before the S10.
- The hook must not change object identity or order of `modified_scores` (it is sorted in place at :1306 and used afterwards); the helper only reads it.

## 9. Open questions for the owner / planner
1. Is `base_utility` worth the extra join, or is the final utility enough for A1? 
2. Tick index sidecar now or later?
3. Should the record also say whether the winner was adopted (the `evaluate_project_switch` outcome), or is the sort winner enough for the A3/A1 reviews? The plan says sort winner only: adoption is spread over several returns after :1313 and would need more hooks.
4. Entity filter env var now or only if the measured volume needs it?

## 10. Order of work
Tests first (the twin, the record shape, the flag-off no-file case, the defect case), then the module and hook, then the Kernel wiring, then the adventure fix, then docs and the ledger. Targeted tests and the affected trees (tests/unit/observability, tests/integration/observability, tests/architecture, tests/unit/ai, intelligence tests, mypy and the code-health gate), and the twin hash run under an S9 before any S10.

## Close note (written at close, 2026-12-07)
The plan above was written before any code. What changed in the build: the slot and the winner-floor constant live in `src/core/active_goal_choice_trace.py` (not in observability); the Kernel starts and stops the writer through `start_goal_choice_trace` and `stop_goal_choice_trace` in `decision_trace_writer.py`; the adventure writer keeps its own copy of `decide()`'s rule (no `rank_candidates`, no `src.domains` import), held equal by a test on six option sets; `_rank_tier5_candidates` was extracted from `evaluate_strategic_intent` unchanged to stay under the length ceiling; the record builder takes `(base_scores, final_scores)`. See the ticket's Implementation Notes.
