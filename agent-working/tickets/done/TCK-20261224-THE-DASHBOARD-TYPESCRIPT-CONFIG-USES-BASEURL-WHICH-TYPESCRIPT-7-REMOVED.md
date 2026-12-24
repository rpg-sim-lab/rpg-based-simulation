---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-DASHBOARD-TYPESCRIPT-CONFIG-USES-BASEURL-WHICH-TYPESCRIPT-7-REMOVED
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-DASHBOARD-TYPESCRIPT-CONFIG-USES-BASEURL-WHICH-TYPESCRIPT-7-REMOVED

## Title
The agent ops dashboard's TypeScript config uses baseUrl, which TypeScript 7 removed

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Source: lead-planner-u24, 2026-12-24, from the CI of Dependabot PR #1197 at b0921fe0be1081b3f7ced1859b2066ddeca041fa. Status: read in the job log by testing-planner.

All 145 dashboard tests pass there, then the build stops with TS5102 "Option 'baseUrl' has been removed" at dashboard-frontend/tsconfig.app.json(26,5) and tsconfig.test.json(26,5). These are the only errors in the log; more may follow once they are fixed, because the build stopped there.

## Scope
1. Remove the `baseUrl` line from both files. The `paths` entry is already relative (`./src/*`), and no import in dashboard-frontend/src was found that needs baseUrl to resolve.
2. Build and test on the current TypeScript 5.9 (the "Agent ops dashboard frontend" CI job).

## Out of Scope
- Any package version. #1197 stays Dependabot's.
- frontend/tsconfig.app.json, which has the same option: its TypeScript majors are held in .github/dependabot.yml.

## Acceptance Criteria
- No `baseUrl` in dashboard-frontend/tsconfig*.json.
- The "Agent ops dashboard frontend" CI job is green on the PR.
- After the merge and a Dependabot rebase of #1197, testing-planner reads that job again. If TypeScript 7 fails for another reason, TypeScript is split out of the update group instead.

## Related Tickets
- TCK-20261224-CI-BUILDS-AND-TESTS-THE-AGENT-OPS-DASHBOARD-FRONTEND (the CI job that found this)
- TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
dashboard-frontend/tsconfig.app.json; dashboard-frontend/tsconfig.test.json

## Assumptions / Open Questions
Rides the next testing PR. Allowed by the owner, #1093 8015742335 (no src/, data/ or config/ change).

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
TypeScript 7 refuses the removed option, so the dashboard's major updates cannot merge.

## Approach
Remove the option; the path alias does not need it.

## Revert Path
Revert the commit.

## Implementation Notes
Removed the one `baseUrl` line from each file. `paths` is unchanged. testing-planner read the change at d9ca25237 with no findings.

## Test Summary
The "Agent ops dashboard frontend" CI job (build and tests on TypeScript 5.9) passed on PR #1268 at d9ca25237. No local run. TypeScript 7 is not tested here: #1197's job is read again after its rebase.

## Files Changed
dashboard-frontend/tsconfig.app.json; dashboard-frontend/tsconfig.test.json

## Completion Summary
The dashboard TypeScript config no longer uses the removed `baseUrl` option; CI builds and tests it green.
