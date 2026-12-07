---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
artifact_type: test_plan
tags: []
---
# Test plan: goal-choice trace
Written by rpg-implementer-3 on 2026-12-07 before any code. Runs need an S9 from the lead and HOST GO from rpg-planner; only inspection was done so far.

| id | test | level | pass |
|---|---|---|---|
| T1 | `GoalChoiceRecord` builds from a hand-made candidate list: order = (-utility, kind), outcome enum per row (winner, lower_rank, below_floor, no_target), n_zero_utility, floor read from the code's constant; serialises with sorted keys and 4-place floats | unit | exact dict |
| T2 | winner None when nothing clears the floor or has a target; record still written with all candidates | unit | winner null |
| T3 | `base_utility` joins by kind; null on no 1:1 match; a committed-intention candidate is flagged | unit | as stated |
| T4 | flag off (default in every mode incl. DEBUG, CERTIFICATION): a real Kernel run creates no writer, no thread, no `goal_choice_trace.jsonl`; the slot is None; `record_goal_choice` returns before building anything (patch the builder to raise) | integration | no file, no raise |
| T5 | flag on via env: file exists after shutdown; one line per evaluation; ticks ascending; summary file counts equal the line count and dropped is 0 | integration | counts equal |
| T6 | tiny queue: overflow drops are counted in the summary and the file stays valid JSONL | unit/integration | dropped > 0, valid lines |
| T7 | adventure defect: options where a blocked one outscores every valid one, and the all-blocked case: the trace's `selected` and `runner_up_scores` follow `decide()`; blocked rows carry `blocked: true`; `selected=None` keeps the old behaviour | unit | matches decide() |
| T8 | one entity-tick evaluated by both call paths: assert how many records appear; add `call_site` or de-dup if two | integration | documented behaviour |
| T9 | **twin**: the same seeded scenario with the trace on vs off: equal final `CanonicalStateHasher.get_hash` and equal per-tick hashes (and, on the real gate world under an S9, 3 worlds s42 with the equality read at a stated tick count) | integration + S9 run | hashes equal |
| T10 | architecture guard: the writer's `write_record` has no file I/O call (copy of the existing AST guard); the slot module imports nothing from `src.observability.cognition` or `src.observability.queue`; the hook module has no rng/random/time tokens | architecture | passes |
| T11 | determinism: two seeded runs with the trace on give identical `goal_choice_trace.jsonl` (like test_decision_trace_determinism.py; assert dropped == 0) | integration | identical |
| T12 | existing trace tests updated for the defect (test_decision_trace.py, test_phase17_decision_trace_contract.py, test_decision_trace_determinism.py, the presenter and inspector tests) | unit | pass |

Scope before any S10 (value/behaviour rule): tests/unit/observability, tests/integration/observability, tests/architecture, the intelligence/strategic and adventure tests, the API decisions tests, plus mypy and the code-health gate. The twin hash on a gate world, and the timing flag (trace on vs off, same arm, reported only), run under an S9 as a read of a frozen tree, not on the host without a GO.

## Close note (written at close, 2026-12-07)
Run: targeted pytest, two whole-tree chains, tests/cli and tests/api, `import_contracts ci`, and four twin runs (trace on vs off, equal final and sampled state hashes). The ticket's Test Summary and Implementation Notes carry the results. The test of the writer's copy of the winner rule uses six option sets (the shared-function and purity tests of the first plan were dropped with `rank_candidates`).
