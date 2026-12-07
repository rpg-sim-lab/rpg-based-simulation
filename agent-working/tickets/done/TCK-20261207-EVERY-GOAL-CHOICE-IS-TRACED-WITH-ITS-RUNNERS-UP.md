---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP

## Title
Every goal choice is traced with the winner, its runners-up and their scores: check what the existing decision trace covers and build only the gap

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Cognition part A4, on lane C. The brief said only adventure routes are traced. lead-planner-u24 corrected that at #1045 7471427457: src/observability/cognition/decision_trace_writer.py:118-137 writes runner_up_scores (the winner plus 2 runners-up) to decision_trace.jsonl. That was TCK-20260627-P1H-GOAL-RUNNERUP, INFRA-211. The equality replay lacked it because that run didn't write decision_trace.jsonl.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. **Check first (rpg-planner's read, before any code):**
   - which observability mode or setting writes decision_trace.jsonl;
   - whether it covers every goal choice, every tick, every body, or only some paths;
   - whether the gate-world runs and replays can turn it on;
   - what it costs.
2. Build only what's missing, report-only and off by default. For example, a mode that the A1 and A3 runs can switch on, or coverage for choices the writer skips today.
3. If nothing is missing, close it as covered, with the read as evidence.

## Out of Scope
- Any change to goal scoring.
- Turning the trace on by default.

## Acceptance Criteria
- The read is written up with file:line: the modes, what's covered, the cost.
- Either the gap is built, off by default, with tests (trace on vs off gives an equal state hash on one gate world, under an S9), or the ticket closes with the read.
- A1 can read the trace.

## Related Tickets
- TCK-20260627-P1H-GOAL-RUNNERUP (done)
- TCK-20260703-SIMQ-UPLIFT3-GOAL-TRACE (closed as duplicate)
Part A siblings:
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
- TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING

## Related Docs
- docs/observability/ (decision_trace_contract)
- parity ledger INFRA-211
- docs/audits/D15_entity_decision_inspection.md Gap 1

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP/ (plan, investigation, test plan)

## Related Code Areas
- src/observability/cognition/decision_trace_writer.py
- the brain's goal-choice step (execute_brain)

## Assumptions / Open Questions
- Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
A trace file per run, if enabled. No durable sim state.

## Problem
Reviews need to know why each goal won. A trace exists, but it's unclear when it's on and what it covers.

## Approach
Read first (done: /mnt/data2/rpg-measure/cognition_part_a/read1_a4_decision_trace.md, sha256 d3411fe3): the existing trace covers adventure route options only, so the gap is the tier-5 competition across goal kinds (src/systems/strategic_systems/intelligence.py:1260-1313). Build a typed, report-only goal-choice trace behind a new flag `OBS_GOAL_CHOICE_TRACE` that is off in every mode, and fix the adventure writer's winner defect in the same ticket. Full design: agent-working/staging_artifacts/TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP/plan.md.

## Revert Path
Revert the commit. The flag is off by default, so a revert only removes the new files, the one hook call and the adventure writer fix; no durable state or data file changes.

## Implementation Notes
Plan accepted by rpg-planner (2026-12-07): base_utility yes; tick index later; record the sort winner only (the contract names the join with the replay's project change and carries the line "winner = top of the competition, not necessarily the adopted project (lock t+10, switch margin)"); entity filter later.

Code written 2026-12-07 (all runs below are under S9 records on #1045): the slot module `src/core/active_goal_choice_trace.py`; `src/observability/cognition/goal_choice_trace.py` (typed record) and `goal_choice_trace_writer.py`; flag accessor in `src/observability/config.py`; Kernel wiring (writer built only when the mode is not OFF and the flag is on; slot cleared at init and at shutdown; the worker count includes the third worker only when on); one hook call and the named floor constant `TIER5_WINNER_UTILITY_FLOOR` (in `src/core/active_goal_choice_trace.py` after the rework below); the adventure writer fix in `decision_trace_writer.py` (winner = best valid option by (score, confidence, expected benefit), the order `decide()` uses; blocked options follow, flagged `blocked`, never winner or runner-up; with all blocked no route is selected). The adventure scorer's call to the writer is unchanged, so no existing test expectation moves by design (confirmed by the tree chain: no existing test changed). New tests: `tests/unit/observability/test_goal_choice_trace.py`, `test_decision_trace_winner_is_a_valid_option.py`, `tests/integration/observability/test_goal_choice_trace_kernel.py`, `tests/architecture/test_goal_choice_trace_guards.py`. Docs: new `docs/observability/goal_choice_trace_contract.md`; `decision_trace_contract.md`, `docs/guides/observability.md` and parity entry INFRA-211 updated; new parity entry INFRA-441 for the goal-choice trace.

One name differs from the plan: the record field is `n_nonpositive_utility` (kinds scored 0 or less), not `n_zero_utility`.

**Rework after the 2026-12-07 tree run (head ab9ec9f48):** (1) the shared `rank_candidates` was dropped: it made `decision_trace_writer.py` import `src.domains`, which `tests/architecture/test_phase18_import_boundaries.py` pins to three files. Option (c) (the decision code hands the ranked order to the writer) could not be done without changing `write_trace`'s signature, which 20+ existing tests call with unranked lists, so the writer keeps its own copy of decide()'s rule and a test holds the two equal on six option sets. (2) mypy: the queue item is typed `Any` at the shared drain worker. (3) Ceilings: the slot (and the winner-floor constant) moved to `src/core`, the Kernel start/stop moved into two helpers in `decision_trace_writer.py` (kernel.py net -1 line, no new branch), and `evaluate_strategic_intent`'s PH9/PH7/modifier passes moved unchanged into `_rank_tier5_candidates` (the function gets shorter). (4) The write/build signatures take the pair `(base_scores, final_scores)` to stay within the argument limit.

**Runs (executed):** targeted pytest on ab9ec9f48 (115 passed); two tree chains (chain_trees v2 on ab9ec9f48, v3 on da38ebb3e: unit, integration, mechanic_scenarios, architecture, tools, api, mypy, code-health, import contracts); the add-on on da38ebb3e (tests/cli 31 passed, tests/api 195 passed, import_contracts ci 17 kept 0 broken); four twin runs (trace on vs off, equal final and sampled state hashes: frontier_living_world, urban_political, crowded_frontier at 300 ticks seed 42, and frontier_living_world at 2000 ticks seed 42 with 3175 records and 5,172,054 bytes of trace, engine time 162.5 s off and 164.4 s on). The evidence kit is on `evidence/goal-choice-trace-twin-kit` (389c86a72). The known flake `test_live_anomaly_worker.py::test_worker_lifecycle_in_process` failed in both chains (TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN, left alone).

**Pin move (owner #1045 7485776470):** `scope_files` 409 -> 410 and `unbound_files` 277 -> 278 in `tests/unit/tools/test_mechanism_registry_completeness_check.py`, for `src/core/active_goal_choice_trace.py` (a pure helper, left unbound). No other number moved.

**Follow-ups for the testing-planner (guard file `tests/architecture/test_goal_choice_trace_guards.py`):** (a) also check `ast.Import` (not only `ImportFrom`) for `src.observability`; (b) also check `Attribute.attr` for clock, random and uuid names, not only `Name` ids.

## Test Summary
- New tests only; no existing assertion changed except the one owner-approved pin move above.
- `tests/unit/observability/test_goal_choice_trace.py`, `test_decision_trace_winner_is_a_valid_option.py` (six option sets against `decide()`), `tests/integration/observability/test_goal_choice_trace_kernel.py` (trace on vs off, equal state hash on a small Kernel scenario), `tests/architecture/test_goal_choice_trace_guards.py` (5 cases).
- CI on #1084 found two reds my local chains had missed, both fixed in a CI-fix commit: (1) the parity-ledger schema gate (`tests/codebase/test_parity_ledger_schema_gate.py`) rejected INFRA-441's `proof_type: feature` (the enum is parity, contract, differential, regression, null), so that gate belongs in any chain that edits `docs/parity_ledger`; (2) the integration lane runs `-n auto --dist loadgroup`, and my four kernel tests shared fixed run ids that the cleanup fixture deleted across workers ("Manifest not found"), so the run ids are now private to each test.
- Whole-tree chain green except the known flake; mypy 0 new; code-health OK; import contracts 17 kept, 0 broken; tests/cli 31 and tests/api 195 passed; four twin runs equal. The pin test passes after the owner-approved move (rerun recorded in the S10).

## Files Changed
- New: `src/core/active_goal_choice_trace.py`, `src/observability/cognition/goal_choice_trace.py`, `src/observability/cognition/goal_choice_trace_writer.py`, `docs/observability/goal_choice_trace_contract.md`, and the four test files listed above.
- Changed: `src/observability/cognition/decision_trace_writer.py` (winner fix; start and stop helpers), `src/observability/config.py` (flag), `src/engine/kernel.py` (start and stop, net -1 line), `src/systems/strategic_systems/intelligence.py` (trace call; `_rank_tier5_candidates` extracted unchanged), `docs/observability/decision_trace_contract.md`, `docs/guides/observability.md`, `docs/parity_ledger/infrastructure.yaml` (INFRA-211 updated, INFRA-441 new), `tests/unit/tools/test_mechanism_registry_completeness_check.py` (two pins, owner #1045 7485776470).

## Completion Summary
A durable, report-only, off-by-default goal-choice trace now records every tier-5 competition across goal kinds with its winner, runners-up and scores, and the adventure writer no longer names a blocked option as the winner. A trace-on run has the same state hash as a trace-off run on three gate worlds at 300 ticks and on frontier_living_world at 2000 ticks. Cost when on: about 1.6 KB per record (5.2 MB over 2000 ticks on frontier_living_world), 1.2% engine time on that run (one run each, not a verdict). A1 reads `goal_choice_trace.jsonl`. Not covered: the trace stops at the sort winner, so reading the adopted project needs the join with the replay's project change (stated in the contract).
