---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-CI-BUILDS-AND-TESTS-THE-AGENT-OPS-DASHBOARD-FRONTEND
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-CI-BUILDS-AND-TESTS-THE-AGENT-OPS-DASHBOARD-FRONTEND

## Title
CI builds and tests the agent ops dashboard frontend

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Source: lead-planner-u24 and the ubuntu lead, 2026-12-24; the owner allowed it in #1093 8015742335 (names this job). Status: ready, for testing-implementer.

`dashboard-frontend/` has vitest tests and a build (`tsc -b && vite build`), but no CI job runs them. The path filter in test.yml only knows `frontend/`. So the package updates #1197 (7 major) and #1198 (15 minor) are green with nothing built. Both wait for this job.

## Scope
1. A job in .github/workflows/test.yml, a twin of `frontend`: setup-node with the npm cache on dashboard-frontend/package-lock.json, `npm ci`, `npx vitest run`, `npm run build`. Same action pins and Node version as `frontend`.
2. Its own path filter: `DASHBOARD_FRONTEND_RE` and the output `run_dashboard_frontend`, true for dashboard-frontend/** and test.yml, and true in both existing fail-open branches (not a PR; diff failed). Same `if:` shape as `frontend`.
3. Teach tools/delivery/ci_lanes.py the new flag (FLAG table and docstring), and extend tests/static/test_ci_narrow_path_filtered_jobs.py and tests/tools/test_delivery_ci_lanes.py.
4. Correct docs that say what CI runs for the dashboard, if any do (docs/guides/agent_ops_dashboard.md).

## Out of Scope
- Any change under dashboard-frontend/ itself. If its tests or build are red on main today, stop and report: that needs its own ticket.
- Merging #1197 or #1198. Linting (TCK-20261124-FRONTEND-LINT-IS-RED-ON-MAIN-AND-CI-DOES-NOT-RUN-IT).

## Acceptance Criteria
- The PR's own run shows the job running (test.yml changed) and green, with vitest's test count quoted in the PR body.
- The filter is true for a dashboard-frontend/ path and false for a frontend/ path or a docs-only change; a test covers each case and both fail-open branches.
- `frontend` is not triggered by a dashboard-frontend/ path (its pattern is anchored; a test shows it).
- Shown to fail: a scratch commit or a local run with a type error makes the build step red (record it, do not land it).

## Related Tickets
- TCK-20260825-CI-FRONTEND-TEST-COVERAGE-GAP (the same gap, closed for frontend/)
- TCK-20260906-CI-FRONTEND-PATH-FILTER

## Related Docs
- docs/guides/agent_ops_dashboard.md
- docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
- .github/workflows/test.yml
- tools/delivery/ci_lanes.py
- tests/static/test_ci_narrow_path_filtered_jobs.py
- tests/tools/test_delivery_ci_lanes.py

## Assumptions / Open Questions
- A new required check is not wanted: the job reports like `frontend` does.
- #1200 moves the setup-node pin in the same file. If it merges first, use its pin.
- It costs a runner only on PRs that touch the dashboard or test.yml, and on main.

## Durable state, lifecycle and clocks
None.

## Problem
A dashboard package update can break the build with every check green.

## Approach
Copy the frontend job and its path filter for the second frontend.

## Revert Path
Revert the PR.

## Implementation Notes
Allowed by the owner, #1093 8015742335. The job takes the setup-node pin of #1200. test.yml goes from 21 to 22 jobs, within `MAX_JOB_COUNT` 22 (not raised).

## Test Summary
CI run 51481745089, with a scratch type error in `dashboard-frontend/src/main.tsx`: the new job's vitest step passed (15 files, 145 tests) and its Build step failed on that line only (`src/main.tsx(12,7): error TS2322`), so the job can fail and main's dashboard is green. The scratch line is reverted. The first full run after that (51483266448) passed the job but failed five tests that pin the CI job set and filter names; a test-only commit adds the new job to them.

## Files Changed
.github/workflows/test.yml; tools/delivery/ci_lanes.py; tests/static/test_ci_narrow_path_filtered_jobs.py, test_ci_uv_install.py, test_ci_registry_resync_skip_jobs.py, test_ci_step_summary_reporting.py; tests/tools/test_delivery_ci_lanes.py; docs/guides/agent_ops_dashboard.md; docs/guides/delivery_process.md

## Completion Summary
The "Agent ops dashboard frontend" job installs, tests and builds dashboard-frontend/ on PRs that change it or test.yml, and on other events.
