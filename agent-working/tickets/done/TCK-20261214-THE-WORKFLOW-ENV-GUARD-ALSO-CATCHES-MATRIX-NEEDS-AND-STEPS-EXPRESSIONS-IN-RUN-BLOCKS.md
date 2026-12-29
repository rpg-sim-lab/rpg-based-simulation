---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261214-THE-WORKFLOW-ENV-GUARD-ALSO-CATCHES-MATRIX-NEEDS-AND-STEPS-EXPRESSIONS-IN-RUN-BLOCKS
phase: done
date: 2026-12-14
tags: [testing]
---

# TCK-20261214-THE-WORKFLOW-ENV-GUARD-ALSO-CATCHES-MATRIX-NEEDS-AND-STEPS-EXPRESSIONS-IN-RUN-BLOCKS

## Title
The workflow env guard also catches matrix., needs. and steps. expressions in run: blocks

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Follow-up from rpg-planner's review of #1124 (rpg-stage.yml), 2026-12-14. The static guard
tests/static/test_workflow_run_blocks_take_github_context_via_env.py (from TCK-20261019-TEST-WORKFLOWS-GITHUB-CONTEXT-VIA-ENV-NOT-RUN)
flags only `${{ github.* }}` and `${{ inputs.* }}` inside `run:`. `needs.*.outputs` and `steps.*.outputs` can carry values a
previous step derived from untrusted input, and a `matrix` built with fromJSON from such outputs can too. All three are substituted
into the shell text before the shell runs, exactly like github/inputs.

## Scope
1. Extend the guard's CONTEXT regex to `github|inputs|matrix|needs|steps`.
2. Move the six current uses in testing's workflows to the step `env:` + `"${VAR}"` form (found 2026-12-14 at main 16f839f2b):
   - test.yml, job scenario-lane, step "Job summary": `${{ steps.started.outputs.t }}`
   - slow-regression.yml, job slow, step "Slow regression step outcomes": `steps.corpus_diversity.outcome`,
     `steps.slow_tests.outcome`, `steps.legacy_regression.outcome`
   - rpg-gate-report.yml, job shard: "Run the matrix for one world (fresh process per seed)" and "Goal variety of the lowest seed
     (report only)": `${{ matrix.world }}`
3. Self-test: one bad example each for matrix, needs and steps; the env form stays accepted.
4. Add rpg-stage.yml to the guard's FILES list (rpg-planner yes, 2026-12-14; only once #1124 is merged so the file is on main).
   Fix any of its run-block uses the widened guard flags the same way, and send rpg-planner the list first (its workflow).
   rpg-measure-stage drift pair: if rpg-gate-report.yml's run lines change, tell rpg-planner.

## Out of Scope
- Workflows outside testing's ownership, except rpg-stage.yml (rpg-planner yes 2026-12-14).
- Any behaviour change of the workflows (values are the same; only how they reach the shell).

## Acceptance Criteria
- AC1: The guard flags `${{ matrix.* }}`, `${{ needs.* }}` and `${{ steps.* }}` inside `run:`, with a self-test for each.
- AC2: The guarded workflows pass the guard; each moved value reaches the script through `env:` with the same name and value.
- AC3: actionlint (or the repo's workflow lint) is clean on the touched workflows.
- AC4: A workflow_dispatch or PR run of each touched workflow shows the moved steps behaving as before (the rpg-gate-report shard
  still runs its world; the slow-regression outcome summary still prints the three outcomes).

## Related Tickets
- TCK-20261019-TEST-WORKFLOWS-GITHUB-CONTEXT-VIA-ENV-NOT-RUN (the guard)
- TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS (#1124, where the gap was noticed)

## Related Docs
- none

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261019-TEST-WORKFLOWS-GITHUB-CONTEXT-VIA-ENV-NOT-RUN/

## Related Code Areas
- tests/static/test_workflow_run_blocks_take_github_context_via_env.py
- .github/workflows/test.yml, slow-regression.yml, rpg-gate-report.yml

## Assumptions / Open Questions
- HELD until M1 closes (standing no-todo-pickup rule); filed, not dispatched.
- Is the matrix in rpg-gate-report.yml fed from a needs output (fromJSON)? If so, it is the most relevant of the six; confirm in
  the fix.

## Durable state, lifecycle and clocks
None (CI configuration and a static test).

## Problem
The env guard misses matrix., needs. and steps. expressions in run: blocks, which are substituted into shell text like
github./inputs.

## Approach
Widen the regex, move the six current uses to env, add self-tests.

## Revert Path
Revert the PR; the workflows return to inline expressions and the guard to its old regex.

## Implementation Notes
The guard's regex covers `matrix.`, `needs.` and `steps.`; the six uses in testing's workflows read the same value from the step's `env:`. `rpg-stage.yml` was already guarded and had no use. The rpg-gate-report matrix is built with `fromJSON` from a `needs` output. rpg-planner was sent the two changed run lines. The shape test of the slow workflow now reads the outcomes from `env:`.

## Test Summary
Host job q700 on a9f6bcf48ab0b791e87fdd2107ed470507aba82a (run_todo_closes_tests.v1.sh): 239 passed, 64 skipped, rc=0.

## Files Changed
- .github/workflows/test.yml
- .github/workflows/slow-regression.yml
- .github/workflows/rpg-gate-report.yml
- tests/static/test_workflow_run_blocks_take_github_context_via_env.py
- tests/static/test_ci_slow_workflow_shape.py

## Completion Summary
AC1 and AC2 are met. AC3: the repo has no actionlint; the guard and shape tests parse the workflows. `publish-images.yml` has `matrix.` and `steps.` uses in `run:` blocks and is not covered by the guard (outside this ticket's scope).

AC4 is left open for testing-planner: the slow-regression summary can be read in the first scheduled run after the merge, and the rpg-gate-report steps only run by hand, so they are covered by the shape tests until someone starts one.
