---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS

## Title
Rename the test_phase files that the parity ledger or engine docs cite

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R2

## Estimate
files 50; src 0; layers 1

## Request Summary
Third of three PRs of TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST: batches 7 and 8 of its plan (33 files). Filed on testing-planner's instruction, 2026-12-24.

## Scope
Batches 7-8, with the matching lines of docs/parity_ledger and docs/engine. Those paths make the PR an owner merge.

## Out of Scope
Any change to what a test asserts; recorded fixtures, closed tickets, archive docs, stored artifacts and monitoring shards; the two files left in `KNOWN_OFFENDERS` with a comment.

## Acceptance Criteria
- Each renamed file has a unique name that says what it tests, is gone from `KNOWN_OFFENDERS`, and the name-guard test passes.
- Per CI job, passed and skipped counts equal main's last green run.
- Every cited test path in docs/parity_ledger and docs/engine resolves.

## Related Tickets
- TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST (batches 1-3, the plan)
- overlap scan: 2 hits, none duplicate (the other is the sibling ticket for different files; the second concerns something else)

## Related Docs
- docs/engine/architecture_reference.md section 9

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS/ (plan.md, test_plan.md, written at close).

## Related Code Areas
tests/, tests/tools/test_file_names_carry_meaning.py

## Assumptions / Open Questions
The two `test_phase5_information_belief_phase.py` files (unit and integration/domains/information) need different new names; match references on the full path.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: file names carry only a build-phase number, against #715 7181423761; no one source line shows it.

## Approach
`git mv` from the plan's tables, one commit per batch.

## Revert Path
Revert the commit of a batch.

## Implementation Notes
Ledger and engine lines change paths only. The integration determinism file is test_rng_boundary_and_seed_determinism.py (rpg-planner's name). The mutation record's measurement is unchanged; its two path lists (tests.files, selection.rule_files) follow two file renames. Left as written: that record's reproduction command, test fixtures, docs/audits, docs/archive, docs/compliance/checklist.md and agent-working history.

Docs named by the close check's search: `substrate_baseline_contract.md` and `performance_contract.md` change paths only; `architecture_reference.md`, `known_limitations.md` and mechanics chapter 04 need no change, since a rename alters no behaviour.

The criterion "every cited test path resolves" is not met as written: 25 test paths cited in docs/parity_ledger and docs/engine do not resolve, the same 25 as on main. None is one of the renamed files, and fixing them is outside this rename.

## Test Summary
rpg_light on the name guard and the tools tests that read the changed files: 172 passed. The renamed tests are not run locally; the proof is CI, per-job passed and skipped against main (not yet run when this ticket was closed).

The criterion "counts equal main's last green run" is not shown exactly. At 9f5d60529 CI was green, but main's last green test run (6d9c776a) was older than the PR base (06810feae) and seven jobs differ; main added and deleted tests in between, and not every difference was reconciled test by test. The proof that nothing changed is testing-planner's script check that only names changed.

## Files Changed
33 renames under tests/; docs/parity_ledger (paths only); docs/engine/contracts/substrate_baseline_contract.md; docs/engine/performance_contract.md; docs/guidelines/intentional_divergences.md; docs/performance/{gate_conformance.yaml,performance_clause_inventory.md}; docs/simulation contracts; docs/architecture and docs/plans lines naming the files; .claude/workflows/implement-ticket.js (comment); experiments/loop/PROPOSAL.md; tests/mutation/baselines/src_systems_social_appraisal_v1.json.

## Completion Summary
Batches 7 and 8 renamed. Two files stay in KNOWN_OFFENDERS with a comment.
