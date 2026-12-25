---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261121-RPG-GATE-REBASELINE-AFTER-THE-NONE-KIND-GROUP-HASH-MOVE
phase: open
date: 2026-11-21
tags: []
---

# TCK-20261121-RPG-GATE-REBASELINE-AFTER-THE-NONE-KIND-GROUP-HASH-MOVE

## Title
Record one new reference for the rpg gate after the Milestone 1 close, if the gate is kept

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P2

## Request Summary
Rewritten by rpg-planner on 2026-12-25 to match row G5 of the Milestone 1 disclosure (`docs/plans/systemic_world/m1_disclosure.md`). The gate's reference (v2) is past its stale date, and its harness hash differs (run 51586756071: 280 rows stale, no comparison possible). The first version of this ticket (2026-11-21, #715 7056998775) allowed a new reference only when no existing value had changed. Months of behaviour changes make that impossible, so the changed values go to the owner instead.

## Scope
1. FIRST, at the first milestone review after the close: rpg-planner brings the question "keep or retire the gate report" (what it caught since the close, what the daily batch and the nightly quality run already catch). If it is retired, this ticket closes with that decision and nothing below is done.
2. If it is kept: read the causes of the red starvation cells first (TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS, TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL), so that a defect is not saved as normal.
3. Take one full gate run on main. Build the candidate from its documents (`rpg_gate_candidate` refuses missing data and any disagreement of sha, harness hash or ticks).
4. List every changed value of an existing row, grouped by cause, and take the list to the owner. Only after his answer, record the new version with `python -m tools.test_architecture.rpg_gate_baseline rebaseline ...`, citing this ticket and his comment.
5. Read the first gate run on main after it.

## Out of Scope
- Changing a metric, the config or `rpg_gate_known.yaml`.
- Recording a value whose cause is a known defect as if it were normal.

## Acceptance Criteria
1. The keep-or-retire decision is recorded here with its comment id.
2. If kept: the run id, head sha and harness hash of the candidate are recorded here.
3. If kept: the owner has seen the list of changed values, and his answer is cited in the PR that records the new version.
4. If kept: the first gate run on main afterwards reads the reference as fresh.

## Related Tickets
- TCK-20261121-RPG-GATE-METRICS-REJECT-A-NON-EATING-KIND-GROUP-AS-UNDECLARED (the change that moves the hash)
- TCK-20261119-RPG-GATE-RERUN-ONLY-NEW-ROWS-AND-A-BASELINE-DIFF-AGAINST-MAIN (the rerun-skip that falls back until this lands)

## Related Docs
- `docs/plans/test_architecture/reference/rpg_gate_baseline_format.md` (Staleness, Re-baseline, Candidate and recording)

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/rpg_gate_baseline.py` (`rebaseline`), `rpg_gate_candidate.py`
- `tests/simulation_quality/rpg_gate/baselines/`

## Assumptions / Open Questions
- Keep or retire: decided at the first milestone review (scope 1).
- Who runs `rebaseline`: testing-planner plans it.

## Durable state, lifecycle and clocks
The baseline file is a durable, versioned, immutable artefact (a new version is written; the old one is kept). Its lifecycle is defined by baseline_format.md; this ticket adds one version.

## Implementation Notes
- 2026-12-25 (rpg-planner): scope rewritten after #1389 (da8b18ed7). Starts at the first milestone review, not before.

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): The fix ticket (…-METRICS-REJECT-A-NON-EATING-KIND-GROUP-AS-UNDECLARED) is done, but no re-record has followed: the last baseline commit is bb26e4e5f (11-17). The v3 re-record is HELD until the O3 fix and the attacker-motive redesign land. Disposition: this re-record goes in with the v3 re-record and stays HELD with it, not run on its own.

## Test Summary
Not applicable.

## Files Changed
This ticket only.

## Completion Summary
Open.
