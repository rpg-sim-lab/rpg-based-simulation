---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-DASHBOARD-BUILD-DOES-NOT-KNOW-THE-JEST-DOM-MATCHERS-UNDER-VITEST-5
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-DASHBOARD-BUILD-DOES-NOT-KNOW-THE-JEST-DOM-MATCHERS-UNDER-VITEST-5

## Title
The dashboard build knows the jest-dom matchers under vitest 5

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 1; src none; layers 1

## Request Summary
Source: testing-planner, 2026-12-24, from the dashboard job of #1197 (npm major updates). Status: ready. Picked up under #1093 8015742335 (no src, data or config change).

On the rebased #1197 (f20b3f446, job 159310408341) all 145 dashboard tests pass, but `npm run build` fails with 114 errors, all TS2339 of one kind: matchers such as toBeInTheDocument do not exist on vitest's Assertion type.

## Scope
1. `dashboard-frontend/src/test/setup.ts` imports `@testing-library/jest-dom`. Try the library's vitest entry, `@testing-library/jest-dom/vitest`, which adds the matcher types to vitest itself.
2. Prove it on CI with the versions from #1197: a draft branch of your own on top of that head, never a push to the Dependabot branch.
3. If that import is not enough, report the remaining errors and the version that causes them, before trying anything else.

## Out of Scope
- The version updates themselves (#1197).
- Any change to what the dashboard tests check, and `any` casts or ts-ignore lines to silence the errors.
- `frontend/`.

## Acceptance Criteria
1. The dashboard job (install, tests, build) is green with main's versions.
2. The same job is green on a draft branch with #1197's versions plus this change; the run id is in the ticket.
3. The number of dashboard tests has not dropped (145).

## Related Tickets
- TCK-20261224-THE-DASHBOARD-TYPESCRIPT-CONFIG-USES-BASEURL-WHICH-TYPESCRIPT-7-REMOVED (done)
- TCK-20261224-CI-BUILDS-AND-TESTS-THE-AGENT-OPS-DASHBOARD-FRONTEND (done)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `dashboard-frontend/src/test/setup.ts`
- `dashboard-frontend/tsconfig.test.json`

## Assumptions / Open Questions
- The cause is inferred from the errors and the import; not tried yet.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
#1197 cannot merge: its dashboard build is red on types only (dashboard-frontend/src/test/setup.ts:1).

## Approach
Switch the setup import to the vitest entry, prove it with both version sets, then rebase #1197.

## Revert Path
Revert the commit: the old import returns, and #1197 stays blocked.

## Implementation Notes
- `dashboard-frontend/src/test/setup.ts` imports `@testing-library/jest-dom/vitest`. That one line was enough; no casts or ignore lines.
- The throwaway draft #1287 (#1197 head f20b3f446 plus the change) was closed unmerged; its branch is left, deleting it is the owner's. The Dependabot branch was not pushed to.

## Test Summary
Job "Agent ops dashboard frontend", install, tests and build, EXECUTED on GitHub, nothing run on the host:
- main's versions (vitest 4.1.12): green, 145 of 145 tests, run 51549918977 job 159323362080 (#1288, head 5df654556).
- #1197's versions (vitest 5.1.2): green, 145 of 145 tests, run 51549899758 job 159327048652 (#1287, head 7ab9db51b).

## Files Changed
- dashboard-frontend/src/test/setup.ts

## Completion Summary
The dashboard build knows the jest-dom matchers under vitest 4 and 5. #1197 needs a rebase after this merges.
