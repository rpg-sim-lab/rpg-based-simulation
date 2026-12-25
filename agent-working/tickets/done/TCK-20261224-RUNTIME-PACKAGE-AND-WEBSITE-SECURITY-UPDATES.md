---
status: historical
layer: website
authority: P2
audience: agent
ticket_id: TCK-20261224-RUNTIME-PACKAGE-AND-WEBSITE-SECURITY-UPDATES
phase: done
date: 2026-12-24
tags: [security]
---

# TCK-20261224-RUNTIME-PACKAGE-AND-WEBSITE-SECURITY-UPDATES

## Title
Runtime Python packages are updated and the website's postcss-selector-parser alert is fixed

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
Dependabot #1201 bundles runtime packages with code-health tools and is red because of prek 0.6.1. This ticket takes only the runtime and test packages. The code-health tools go in the codebase PR of TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP. It also handles the open Dependabot alerts #309 to #315 in `website/package-lock.json`: #309 (postcss-selector-parser) is fixed; #310 to #315 (domutils, two of them high) stay open, because the fixed version breaks the build (see Implementation Notes). Owner: #1093 8004243369.

## Scope
- `uv.lock`: fastapi 0.168.4, starlette 1.11.2, prometheus-client 0.27.0, redis 8.2.1, pyyaml 6.0.5, hypothesis 6.177.3, coverage 7.18.0.
- `website/`: postcss-selector-parser to 7.1.8 or later, by one top-level override.
- Ride-alongs: pending rows in `agent-working/lead/rules_in_force.md`, and `agent-working/lead/deferred_backlog.md`.

## Out of Scope
- mypy, ruff, pyrefly, ast-grep-cli, import-linter (codebase PR); prek (its own ticket); pytest-xdist and locust.
- `frontend/` and `dashboard-frontend/` (#1197, #1198, #1199).
- Audit findings with no usable fix (domutils, parse5, css-what).

## Acceptance Criteria
1. The API and integration tests pass in CI with the new lock.
2. Every tracked YAML file parses to the same value under pyyaml 6.0.4 and 6.0.5.
3. `npm ci` and `npm run build` pass in `website/` with the new lock, and no copy of postcss-selector-parser is below 7.1.8.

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
- domutils can move once cheerio and cheerio-select accept domutils 4. Their latest releases (1.2.0 and 2.1.0) still ask for 3.x.

## Durable state, lifecycle and clocks
None: no simulation state is touched.

## Problem
Runtime packages are behind, and the website lock file has open security alerts.

## Approach
Raise only the named packages in `uv.lock`. Override postcss-selector-parser at the top level, replacing two narrower overrides.

## Revert Path
Revert the commit; no data or state depends on the versions.

## Implementation Notes
- pyyaml: 292 tracked YAML files, 130 under `data/`, were loaded with SafeLoader and CSafeLoader under both versions. Hashes of the typed values are identical for every file (one test fixture is malformed on purpose and fails the same way).

- domutils: an override to 4.1.2 installs, but `npm run build` then fails in the search plugin (`TypeError: adapter.isTag is not a function`, css-select called from cheerio-select). The override was removed. domutils is used only while the site is built, on our own pages.

## Test Summary
- `website/` with the final lock (node 24.22.1): `npm ci` rc 0, `npm run build` rc 0 with deploy-docs.yml's URLs, every postcss-selector-parser copy at 7.2.1.
- pyyaml comparison: identical (above).
- API and integration tests: CI on the PR.

## Files Changed
- `uv.lock`, `website/package.json`, `website/package-lock.json`, `agent-working/lead/rules_in_force.md`, `agent-working/lead/deferred_backlog.md`

## Completion Summary
Seven runtime and test packages are raised in `uv.lock`, and the postcss-selector-parser alert is fixed in the website lock. The six domutils alerts stay open until cheerio accepts domutils 4.
