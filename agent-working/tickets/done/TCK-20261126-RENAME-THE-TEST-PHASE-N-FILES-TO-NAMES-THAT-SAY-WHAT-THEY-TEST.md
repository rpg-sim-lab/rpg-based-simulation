---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST
phase: done
date: 2026-11-26
tags: []
---

# TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST

## Title
Rename the `test_phase<N>_*` files (and the other bare-code file names) to names that say what they test

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P3

## Request Summary
Owner direction #715 7181423761: file names say what they do, with no bare internal codes. `tests/tools/test_file_names_carry_meaning.py` (landed with the K3 PR) fails on a NEW offender and lists the existing ones in `KNOWN_OFFENDERS`. Scan of the K3 branch (rule: a whole token `k<N>`, `phase<N>`, `step<N>`, `s<N>`, `f<N>`, `m<N>` or a leading `v<N>` in a `.py` or `.sh` basename under tools/ or tests/): 199 files, of which 191 are `test_phase<N>_*` and 8 others (`tests/integration/kernel/test_substrate_freeze_m1.py`, `tests/integration/observability/test_v1_counts_an_unbacked_hunger_drop_through_the_real_kernel.py`, `.../test_v4_counts_a_forbidden_meal_through_the_real_kernel.py`, `tests/simulation_quality/rpg_gate/test_v8_fires.py`, `tests/tools/test_step0_ts_orchestrator.py`, `tests/unit/social/test_contract_lifecycle_phase7.py`, `tests/unit/social/test_social_phase7.py`, `tests/visual_assets/test_v2_terrain_aliases.py`).

## Scope
Narrowed by testing-planner 2026-12-24 to batches 1-3 of the plan (84 files under tests/unit and one tests/integration/domains file), because the whole list is three PRs and each PR must close its own ticket. Dispatched on loan under #1093 8019519134 (non-RPG todo pickup: #1093 8015742335).
`git mv` with no logic or assertion change, references updated outside history, each renamed file removed from `KNOWN_OFFENDERS` in the same commit (one commit per batch). Batches 4-6 and 7-8 are the two hotfix tickets under Related Tickets. Left in `KNOWN_OFFENDERS` with a comment: the file named in `src/` comments, and `test_phase14_role_fit_evaluator.py` (its rename edits registries/mechanisms.yaml).

## Out of Scope
Archive docs, closed tickets, stored artifacts and monitoring shards (history). Any change to what a test asserts. Data files (`.json`, `.yaml`) and `v<N>` version suffixes that come after a name.

## Acceptance Criteria
- The 84 files of batches 1-3 carry names that say what they test, each name unique; each is R100 in git unless its docstring named itself.
- None of them is left in `KNOWN_OFFENDERS`, and the name-guard test passes.
- No behaviour change: per CI job, passed and skipped counts equal main's last green run.

## Related Tickets
- TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH (landed the rule and the kit renames)
- TCK-20261224-RENAME-TEST-PHASE-FILES-IN-INTEGRATION-PERF-ARCHITECTURE-AND-THE-REST (batches 4-6)
- TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS (batches 7-8)

## Related Docs
- docs/engine/architecture_reference.md section 9.1a
- tools/rpg_measure/README.md ("Old names")

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST/ (plan with the name tables, investigation, test_plan)

## Related Code Areas
- tests/ and tools/ (file names only); tests/tools/test_file_names_carry_meaning.py

## Assumptions / Open Questions
Not dispatched. Owner of testing paths (tests/architecture, docs/plans/test_architecture) is testing-planner; the batches that touch `tests/certification` and other testing-authority paths need the lead's testing-authority yes first.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: many file names carry only a build-phase number, against #715 7181423761; no one source line shows it.

## Approach
Rename from the file's content, in per-directory batches.

## Revert Path
Revert the commit of a batch.

## Implementation Notes
Review of 431101f88: `tests/integration/domains/information/test_phase5_information_belief_phase.py` got its old name back and moved to PR 3, because docs/parity_ledger cites it (plan, "Correction").

## Test Summary
rpg_light tests/tools/test_file_names_carry_meaning.py: 7 passed. Renamed unit and integration tests are not run locally; the proof is CI, per-job passed and skipped against main, table in the PR body (not yet run when this ticket was closed).

## Files Changed
84 renames under tests/unit and tests/integration/domains; tests/tools/test_file_names_carry_meaning.py; docs/simulation/domains/{emotion,commitment,time}_contract.md; docs/testing/observability_coverage.md; two new hotfix tickets.

## Completion Summary
Batches 1-3 renamed, one commit each. 31 of the 84 differ from R100, each only in its own path in its docstring. Batches 4-8 are the two hotfix tickets.
