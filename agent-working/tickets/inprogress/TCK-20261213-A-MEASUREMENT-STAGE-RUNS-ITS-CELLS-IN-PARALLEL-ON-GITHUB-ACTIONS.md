---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS
phase: inprogress
date: 2026-12-13
tags: []
---

# TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS

## Title
A measurement stage runs its cells in parallel on GitHub Actions

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner go, about 22:45 on 2026-12-13, logged on #1093 and relayed by lead-planner-u24.
- A day/night stage takes about 13 h on the 6-core, 8 GB host, one cell at a time.
- The repo is public, so standard runners are free, with 16 GB each.
- With a matrix of about 20 jobs, a stage takes about 1-2 h.
- Feasibility: `.claude/handover/drafts/actions-measurement-feasibility/findings_v1.md` (main checkout, sha256 93d5b414), by agent-working-planner-u24.
- Order it so it does not delay the day/night PR.

## Scope
1. Portable kit on an evidence branch (`evidence/measurement-stage-ci-kit`, never in a main PR):
   - the day/night spy and table (from day_night_v5 / spy v3 / table v5) with paths from environment variables;
   - no busy_gate, no systemd-run, no frozen venv; `uv sync --frozen` from the cell's own tree.
2. A `workflow_dispatch` workflow modelled on `.github/workflows/rpg-gate-report.yml`:
   - inputs: base sha, head sha, kit sha (full shas), worlds, seeds and ticks;
   - matrix {arm, world, seed}; each job checks out the arm's sha, runs plain then spy, uploads the cell files;
   - a merge job downloads every cell and runs the table, uploading `table.out`;
   - actions pinned by full SHA with a version comment (TCK-20261019-TEST-WORKFLOWS-PIN-ACTIONS-BY-SHA);
   - github context passed through env, never inline in `run:` (TCK-20261019-TEST-WORKFLOWS-GITHUB-CONTEXT-VIA-ENV-NOT-RUN).
3. Calibration before any real stage: one cell (crowded_frontier, seed 43, 12,000 ticks, base f737a204d) on both host and CI. Compare final_hash, the Python patch version and the uv.lock hash. A mismatch stops the ticket and is reported.
4. Rule, written in `tools/rpg_measure/README.md`: a stage never mixes host and CI cells; the stage header names where it runs.

## Out of Scope
- Moving the daily RPG gate or any test workflow.
- Replay or hash regression (after M1).
- Running the open day/night stage (v5 runs on the host).

## Acceptance Criteria
- The calibration cell gives the same final_hash on host and CI, with the Python patch version and the lock hash recorded for both.
- One real dispatch of a small stage (2 worlds x 2 seeds x 2 arms) ends green; its table matches the same cells' host table byte for byte, or the differences are explained.
- The workflow has only workflow_dispatch as its trigger, with SHA-pinned actions and env-passed context, and passes the repo's workflow lint and static guard.
- The kit record (shas, inputs, run id) is in this ticket's notes, not an S9 on #1093 (12-10 rules).
- The PR names its SimQ coverage: none, tooling only.

## Related Tickets
- TCK-20261213-EACH-MEASUREMENT-PLAN-STATES-WHICH-STAGE-IS-ITS-LAST (the stage header names where it runs)
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (the stages this would have sped up)

## Related Docs
- tools/rpg_measure/README.md
- .github/workflows/rpg-gate-report.yml (the model)

## Related Stored Artifacts
None. Feasibility draft in the main checkout's .claude/handover/drafts (see Request Summary).

## Related Code Areas
- .github/workflows/ (new workflow file)
- /mnt/data2/rpg-measure/day-night/ (host kit, the source of the port)

## Assumptions / Open Questions
- Owner of the new workflow file: the rpg domain (lead-planner-u24 ruling, 2026-12-13). In this ticket's own PR, add `.github/workflows/rpg-stage.yml` to `domains.rpg.owns` in `registries/session_roles.yaml` next to `tools/rpg_measure/**`, with a comment naming this ticket, and run `tools/sessions/validate.py`. testing keeps `rpg-gate-report.yml`; tell testing-planner when steps shared with it change.
- The file is named `rpg-stage.yml`, not the longer name first built: the owns line appears on every rpg role card, and `rpg-measure-stage.yml` put the `rpg-designer` cards at 457 tokens against a budget of 456 (rpg-planner, 2026-12-14).
- Runner minutes and artifact storage limits for about 40 cells per stage: checked in the calibration dispatch.

## Durable state, lifecycle and clocks
None in the simulation. The run artifacts live on GitHub for 30 days (`retention-days: 30`).

## Problem
A measurement stage takes about 13 h on one shared host and blocks every other host job while it runs.

## Approach
Port the kit, run it as an Actions matrix, and prove hash parity on one cell first.

## Revert Path
Delete the workflow file; the host kit is unchanged.

## Implementation Notes

- Follow-up for testing-planner (not done here): the env guard (`tests/static/test_workflow_run_blocks_take_github_context_via_env.py`) flags `github.` and `inputs.` expressions in `run:` blocks, not `matrix.`, `needs.` or `steps.`. Widening it touches every workflow.

## Test Summary

## Files Changed

## Completion Summary
