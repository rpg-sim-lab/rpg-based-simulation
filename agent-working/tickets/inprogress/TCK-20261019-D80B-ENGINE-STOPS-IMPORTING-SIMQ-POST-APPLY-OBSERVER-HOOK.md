---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK
phase: open
date: 2026-10-19
tags: [observability]
---

# TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK

## Title
The engine stops importing SimQ: a generic post-apply observer hook replaces kernel.py's SimQ hub wiring (D80 B)

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Request Summary
Decision 80 (B). The kernel builds SimQ itself: src/engine/kernel.py:230-272 imports src.simulation_quality (the feed, QualityHub, ScoringWeights, QualityPersistence, build_all_scorers), wires `quality_fn=_hub.on_envelope` into EventRecorder, and stops it and reads the report at about 1148-1167. This is step 1 after baseline v1, under memo row 82.

## Scope
Rewritten 2027-01-01 by codebase-planner for today's main; the design is in plan.md.
- The engine owns a small observer interface. A kernel is given its observers by whoever builds it and names none of them.
- SimQ implements the interface from outside `src/engine`. One constant says which observers a normal run has.
- Every Kernel construction site in `src/` and `tools/` passes the observers or is listed with a reason.
- An import-linter contract: `src.engine` must not import `src.simulation_quality`. The one line left in `codebase/structure/import_layers_baseline.txt` goes.

## Out of Scope
- How SimQ reads events (D80 C), scorers, weights and grades (D77).
- Moving the RunLedger onto the hook: it reads the state and returns events, this hook receives finished envelopes (investigation.md).
- The scenario-restore and redelivery tickets: another core each (investigation.md).

## Acceptance Criteria
- The final hash is equal before and after on one gate world, seed 42, 300 ticks, pinned kernel, with observability ON and OFF, both arms from the same main commit. (Replaces "identical to the v1 record on 3 gate worlds": v1 is not comparable with today's main; agreed with rpg-planner 2027-01-01.)
- On the ON run the SimQ score file and report are equal before and after and not empty, and an A/A run shows that they repeat. This also meets memo row 82's paired numbers (rpg-planner, 2027-01-01).
- The new import contract passes and the baseline line is gone.
- A test fails when a construction site that scores loses its observers.
- A test shows that in a normal shutdown the recorder's drain thread has ended before an observer is closed (the recorder waits at most 1 second, as today).
- The API still shows the quality pages and writes the report at the end.

## Related Tickets
- TCK-20261019-RECORD-BASELINE-V1 (must land first)
- TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK, TCK-20261019-D80C-SIMQ-READS-THE-LOSSLESS-EVENT-FILE-OFFLINE, TCK-20261019-D80D-UNGRADED-SIMQ-DATA-REVIEW-ON-THE-V1-RECORD (order B, C, D, then D73)
- TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1 (testing)

## Related Docs
- docs/plans/systemic_world/owner_decision_memo.md rows 77, 80, 82 (82 on rpg-designer-after-v1 ff0a4a9df until it merges)
- docs/plans/systemic_world/v1_disclosure.md (E, Q sections)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
- src/engine/kernel.py, src/engine/run_observer.py (new)
- src/observability/event_recorder.py, src/observability/queue.py (quality_fn)
- src/simulation_quality/wiring.py
- src/api/server.py, src/api/engine_manager.py
- importlinter config

## Assumptions / Open Questions
- World comparison of the strike bundle (rpg-planner): this merges before its BEFORE run or after its AFTER run, never between them. Tell rpg-planner when the PR is open.
- Order and guards per memo row 82 (rpg-designer, user-confirmed 2026-10-19). B, C and D73 may share batch 1 under the PR size rule, each as its own measured step.

## Durable state, lifecycle and clocks
None. An observer belongs to one kernel, is keyed by its run id, is built in `Kernel.__init__` and closed once in `Kernel.shutdown`.

## Problem
The engine imports and builds the scoring module that is meant to watch it from outside, so the engine cannot be changed or run without it.

## Approach
Whoever builds a kernel passes the observers; the kernel sends them each finished event and closes them at the end.

## Revert Path
Revert the PR. No data, checkpoint or config format changes.

## Implementation Notes
**2027-01-01, proof: nothing changed.** Arm A = main 5aef5dd9b, arm B = be11e301c (this change with that main merged); `crowded_frontier`, seed 42, 300 ticks, the gate kernel's pins. Script and results: branch `evidence/observer-hook-proof-kit` at bdd9afdc0. All five runs (A on twice, B on, A off, B off) end on final hash 93c5ca57e808095fbffb2e420f098591e1efd9c94972bd1ea20187975393d8d4. Each run with observability on: 4693 event rows, 4447 score rows, 0 events shed, 0 queue drops; off: no rows. Left out, named after A against A and before arm B ran: `event_id`, `generated_at`, wall time, peak memory and the score-file hash. Outside those, A against A and A against B differ in nothing (420 report fields, 4447 score rows).
**2027-01-01, step 2 tests.** Wide scoped run: 8583 passed, 15 failed. Ten restore-endpoint stubs lacked the new argument (fixed) and the wall-clock inventory was stale (regenerated). `test_bravery_quartile_combat_rate_2x` fails with the same numbers (0.3819 against 0.3145) on the pre-change tree 1262f8530, so it is not from this ticket. Four others found no captured log lines (row file flush count, sweep index build log, event weight volume report, tracing trace id); they pass alone, and everything that ran before them passes on both trees (6481 and 6491 passed). Run with the full argument list and `-k` on those four only, all four fail the same way on both trees (1262f8530 and the branch), so a module loaded at collection causes it and it is not from this ticket.
**2027-01-01, run-data clean-up (S12).** 59 of this session's own run folders from today are deleted; ids in stored_artifacts data_runs_cleanup.txt.
**2027-01-01, plan reviews.** Design-fit: FIT. Rule review against the source: NEEDS_CHANGES with three text corrections (the close contract, error counting in the last drain, a missing test file), all taken into plan.md and test_plan.md; the design did not change.
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Still true: src/engine/kernel.py:258 imports src.simulation_quality.wiring. Clean-up only, no harm to play.

## Test Summary

## Files Changed

## Completion Summary
