---
status: active
layer: website
authority: P2
audience: agent
ticket_id: TCK-20261224-RUNTIME-PACKAGE-AND-WEBSITE-SECURITY-UPDATES
phase: open
date: 2026-12-24
tags: [security]
---

# TCK-20261224-RUNTIME-PACKAGE-AND-WEBSITE-SECURITY-UPDATES

## Title
Runtime Python packages are updated and the website's seven open security alerts are fixed

## Status
INPROGRESS

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Dependabot #1201 bundles runtime packages with code-health tools and is red because of prek 0.6.1. This ticket takes only the runtime and test packages. The code-health tools go in the codebase PR of TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP. It also fixes the open Dependabot alerts #309 to #315 in `website/package-lock.json` (domutils, two of them high; postcss-selector-parser). Owner: #1093 8004243369.

## Scope
- `uv.lock`: fastapi 0.168.4, starlette 1.11.2, prometheus-client 0.27.0, redis 8.2.1, pyyaml 6.0.5, hypothesis 6.177.3, coverage 7.18.0.
- `website/`: domutils to 4.1.0 or later, postcss-selector-parser to 7.1.8 or later, by overrides.
- Ride-alongs: pending rows in `agent-working/lead/rules_in_force.md`, and `agent-working/lead/deferred_backlog.md`.

## Out of Scope
- mypy, ruff, pyrefly, ast-grep-cli, import-linter (codebase PR); prek (its own ticket); pytest-xdist and locust.
- `frontend/` and `dashboard-frontend/` (#1197, #1198, #1199).
- Audit findings with no fix available (parse5, css-what).

## Acceptance Criteria
1. The API and integration tests pass in CI with the new lock.
2. Every tracked YAML file parses to the same value under pyyaml 6.0.4 and 6.0.5.
3. `npm ci` and `npm run build` pass in `website/` with the new lock, and no copy of domutils or postcss-selector-parser is below the fixed version.

## Related Tickets
- TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS
- TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6

## Related Docs
- none

## Related Stored Artifacts
- none yet

## Related Code Areas
- `uv.lock`, `website/package.json`, `website/package-lock.json`

## Assumptions / Open Questions
- domutils 4 is a major version and ESM only, forced on parents that ask for 2.x or 3.x. Only a real build can show that this works.

## Durable state, lifecycle and clocks
None: no simulation state is touched.

## Problem
Runtime packages are behind, and the website lock file has seven open security alerts.

## Approach
Raise only the named packages in `uv.lock`. Override the two npm packages at the top level, replacing two narrower postcss overrides.

## Revert Path
Revert the commit; no data or state depends on the versions.

## Implementation Notes
- pyyaml: 292 tracked YAML files, 130 under `data/`, were loaded with SafeLoader and CSafeLoader under both versions. Hashes of the typed values are identical for every file (one test fixture is malformed on purpose and fails the same way).

## Test Summary
Pending: website build (waits for a free host) and CI.

## Files Changed
- `uv.lock`, `website/package.json`, `website/package-lock.json`, `agent-working/lead/rules_in_force.md`, `agent-working/lead/deferred_backlog.md`

## Completion Summary
