---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES
phase: inprogress
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES

## Title
The daily batch checks one seed under two hash seeds, bodies that repeat one move, tick time, and four hard rules

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 7; src none; layers 1

## Request Summary
Source: owner decision #1093 8024911069 (2026-12-24), which names testing-planner for this change; worlds, rules and limits from rpg-planner, 2026-12-24. Status: open.

The owner asked for three new checks in the daily batch. rpg-planner adds four hard-rule rows that only rpg-gate-report has today; the gate's daily schedule stays until the batch has them.

## Scope
1. **Hash seeds:** one cell runs twice under two PYTHONHASHSEED values; the full state must be equal. A difference is an alarm.
2. **Repeated move or pursuit:** read the replay's REFINED_UPDATE records (`tools/rpg_measure/replay_reader.iter_updates`) inside `nightly_batch_metrics.compute`, before the replay is deleted. The records hold changes only: null means unchanged, so carry values forward.
   - Fields under `update.entity_updates[id]`: `task.work_kind_set`; `task.payload_set` action, reason, target_id, target_position; `new_position`; `navigation.movement_mode_set`.
   - Rule: the same ENTITY_MOVE with the same target and reason for over 100 ticks AND the smallest distance to the target not improving in that time.
   - Left out: sleeping, resting, WORK, INTERACT, HOLD, idle; guards (mode GUARD, reason CONTRACT_OBLIGATION_GUARD or GUARDING_ALLY).
   - Pursuits are decided again every 10 ticks, so do not key on "task unchanged".
   - Report only for the first week, with the count per world. The alarm limit is then set with rpg-planner.
3. **Tick time:** listed per world. A clear slowdown becomes a ticket, not an alarm.
4. **Four hard-rule rows from the RPG gate:** food source, meat conservation, minted coin, undeclared spawns. A break is an alarm. Reuse the gate's metric code; no second copy.

## Out of Scope
- Any change in src/, data/ or config/.
- The gate's other rows: rpg-planner needs them only at a milestone, by hand.
- An alarm on repeated moves in the first week.

## Acceptance Criteria
- [x] 1. rpg-planner has reviewed the repeat check and the four rows on plan.md before code.
- [ ] 2. Each check has a test that makes it fire and one that keeps it quiet, on data with the shape of a real replay. For the repeat check, one long walk that keeps getting closer and one guard stay quiet.
- [ ] 3. The hash-seed check compares the full state, not only the final hash of a summary, and a planted difference turns it red.
- [ ] 4. One dispatch shows all checks on all worlds, with the added run time per cell in the ticket.
- [ ] 5. A check that could not read its data says so and is never shown as passed.

## Related Tickets
- TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS (lands first)
- TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND
- TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/engine/deterministic_execution.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL/`

## Related Code Areas
- `tools/test_architecture/nightly_batch_{metrics,compare}.py`
- `tools/rpg_measure/replay_reader.py`
- `src/observability/rpg_gate_metrics.py` (read only)
- `.github/workflows/nightly-batch.yml`

## Assumptions / Open Questions
- Nobody knows yet how many bodies the repeat check flags today.
- If a needed value is not in the replay, stop and ask rpg-planner; do not add recording to src/.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The batch cannot see a run that depends on the hash seed, a body stuck on one move, a slowdown, or food, meat, coin or bodies that come from nowhere.

## Approach
Compute the checks from the replay and the gate's own metric code inside the batch, report them per world, and raise an alarm only for the hash-seed difference and the hard rules.

## Revert Path
Revert the PR: the batch runs without the new checks.

## Implementation Notes
- `nightly_batch_metrics`: new `hard_rules` (the gate's four `_check_*` on the run ledger's tally) and `state_digests`; `compute` adds `hard_rules`,
  `repeated_moves`, `state_digests`, `hash_seed`, `ticks`, `compute_seconds` to each cell.
- `nightly_batch_state.field_digests`: one sha256 per `AuthoritativeState` field.
- `nightly_batch_repeat`: recompiles the world, applies the `REFINED_UPDATE` changes (ending held moves with `end_overwritten_move`), flags stuck moves.
- `nightly_batch_checks.evaluate` (standard library only): report section, alarms and "not read" lines. `compare.report` takes `known_breaks`;
  `compute_seconds` joins `NOT_COMPARED`.
- `nightly_batch_runs`: `hash-cell` subcommand, `collect --hash-docs`, `known_rule_breaks` validation. Workflow job `hash-seed`.
- Departures from plan.md are listed at its end.

## Test Summary
Result: 0 tests run on this host (no pytest or src import allowed here); CI must run them. No failures known, because none were run.
Done here: AST parse of every changed Python file, YAML parse of config and workflow, ruff and complexipy on the new modules (docstring rules
only remain; `compare.new_pair_lines` complexity is older). mypy was not run (its gate covers `src/` only). AC 2, 3 and 5 stay unchecked until CI
is green; AC 4 needs the one dispatch.

## Files Changed
- tools/test_architecture/nightly_batch_state.py (new)
- tools/test_architecture/nightly_batch_repeat.py (new)
- tools/test_architecture/nightly_batch_checks.py (new)
- tools/test_architecture/nightly_batch_metrics.py
- tools/test_architecture/nightly_batch_compare.py
- tools/test_architecture/nightly_batch_runs.py
- tools/test_architecture/nightly_batch/config.yaml
- .github/workflows/nightly-batch.yml
- docs/testing/nightly_batch_runbook.md
- tests/unit/tools/test_nightly_batch_checks.py (new)
- tests/unit/tools/test_nightly_batch_compare.py
- tests/unit/tools/test_nightly_batch_metrics.py
- tests/unit/tools/test_nightly_batch_runs.py
- agent-working/tickets/inprogress/TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES.md
- agent-working/staging_artifacts/TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES/investigation.md
- agent-working/staging_artifacts/TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES/plan.md

## Completion Summary
The daily batch now checks four hard rules, one cell under a second hash seed, repeated moves and tick time, and a check without data turns the
report red. The code is written and uncommitted; CI has not run it and the one proof dispatch has not been made.
