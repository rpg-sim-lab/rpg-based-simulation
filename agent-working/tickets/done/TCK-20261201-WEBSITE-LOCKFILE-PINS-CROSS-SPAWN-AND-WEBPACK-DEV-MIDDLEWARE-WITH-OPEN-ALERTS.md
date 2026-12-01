---
status: historical
layer: misc
authority: P2
audience: agent
ticket_id: TCK-20261201-WEBSITE-LOCKFILE-PINS-CROSS-SPAWN-AND-WEBPACK-DEV-MIDDLEWARE-WITH-OPEN-ALERTS
phase: done
date: 2026-12-01
tags: []
---

# TCK-20261201-WEBSITE-LOCKFILE-PINS-CROSS-SPAWN-AND-WEBPACK-DEV-MIDDLEWARE-WITH-OPEN-ALERTS

## Title
The docs website's lockfile pins cross-spawn 7.0.6 and webpack-dev-middleware 7.4.5, which have open critical and high Dependabot alerts

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Request Summary
Filed by lead-planner (ubuntu) on 2026-12-01 under the owner's answer "file tickets now" (#715 7299985954, recorded by lead-planner-u24). Then the owner chose to do it now, as a small lead PR (#715 7300062615); push and PR are asked separately. The `frontend/` cross-spawn alert (#253) is rpg-planner's separate ticket.

Open alerts on `website/package-lock.json` (read through the API on 2026-12-01):
- #255, critical: `cross-spawn` 7.0.6, GHSA-ghv9-86vm-4v8m, CVE-2026-137199. Command injection on Windows when spawning batch files. Vulnerable >= 7.0.0, < 7.1.0; fixed in 7.1.0.
- #254, high: `webpack-dev-middleware` 7.4.5, GHSA-g84c-rxfj-3j2c, CVE-2026-76844. Path traversal when `publicPath` has no trailing slash. Vulnerable < 7.4.6; fixed in 7.4.6.

Both are transitive: `execa` 5.1.1 asks `cross-spawn ^7.0.3`; `webpack-dev-server` 5.2.7 asks `webpack-dev-middleware ^7.4.2`. Both ranges allow the fixed versions, so no `overrides` entry should be needed.

Exposure as read, not tested:
- cross-spawn: the advisory says only Windows is affected, and only with untrusted arguments. The docs workflow runs on ubuntu-latest.
- webpack-dev-middleware: used by the dev server (`npm run start`), not by the published static site. `baseUrl` is `/` by default and `/rpg-based-simulation/` in deploy-docs.yml; both end in a slash, which the advisory names as the workaround.

The advisory TEXT for #254 says there is no 7.x backport, while its version metadata (updated 2026-11-30) says 7.4.6. The metadata is right: the published 7.4.6 package adds the containment check in `dist/utils/getFilenameFromUrl.js` (7.4.5 and 7.4.6 tarballs compared on 2026-12-01).

## Scope
- Refresh `website/package-lock.json` so `cross-spawn` resolves to 7.1.1 or later in 7.x (7.1.1 fixes a further Windows-only injection, GHSA-w3gc-668g-rf8f, found while reading the release notes), and `webpack-dev-middleware` to 7.4.6 or later in 7.x.

## Out of Scope
- `frontend/package-lock.json` (rpg-planner's ticket).
- webpack-dev-middleware 8.x, and any other dependency bump in `website/`.
- The pending Dependabot PRs #1038 to #1041.

## Acceptance Criteria
- `website/package-lock.json` has `cross-spawn` >= 7.1.1 and `webpack-dev-middleware` >= 7.4.6, and no older copy of either remains.
- The lockfile diff changes only those two packages' entries, plus any dependency they newly need, which is named in the ticket.
- `npm ci` then `npm run build` in `website/` succeed.
- `npm run start` serves the home page once, because the dev server is the part that uses webpack-dev-middleware.

## Related Tickets
- TCK-20261109-WEBSITE-LOCKFILE-PINS-JOI-AND-FOLLOW-REDIRECTS-WITH-OPEN-HIGH-ALERTS (the same kind of fix; its recipe applies)
- TCK-20261108-WEBSITE-DEV-SERVER-PULLS-A-UUID-WITH-AN-OPEN-SECURITY-ALERT
- TCK-20261025-WEBSITE-AND-DASHBOARD-LOCKFILE-SECURITY-BUMPS

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
website/package-lock.json

## Assumptions / Open Questions
- 7.1.x rejects line breaks in batch-file arguments on Windows. The website build doesn't run on Windows in CI.

## Durable state, lifecycle and clocks
None: a lockfile only. No simulation code or state.

## Problem
Two transitive packages in the docs website's lockfile have open critical and high alerts. The exposure read here is small, but the alerts stay open and no Dependabot PR exists for them.

## Approach
`npm update cross-spawn webpack-dev-middleware --package-lock-only` in `website/`, then check the diff, build, and start the dev server once.

## Revert Path
Revert the lockfile commit.

## Implementation Notes
Ran `npm update cross-spawn webpack-dev-middleware --package-lock-only` in `website/` (Node 20.19.4, npm 9.2.0). The diff changes only those two entries: cross-spawn 7.0.6 to 7.1.2, webpack-dev-middleware 7.4.5 to 7.4.6. No `overrides` entry and no new dependency.
Read the published 7.0.6 to 7.1.2 code diff of cross-spawn: Windows escaping and path lookup, plus always closing a file descriptor. Its new `prepare` script (husky) doesn't run on a registry install. Read the 7.4.5 to 7.4.6 diff of webpack-dev-middleware: one containment check.

## Test Summary
- Under `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 4-5`: `npm ci` exit 0, then `npm ls` shows cross-spawn 7.1.2 (under execa 5.1.1) and webpack-dev-middleware 7.4.6 (under webpack-dev-server 5.2.7), one copy each. `npm audit`: 0 vulnerabilities.
- `npm run build` with CI's DOCS_URL and DOCS_BASE_URL exited 0: "[SUCCESS] Generated static files in \"build\"".
- Dev server (`docusaurus start` on 127.0.0.1:3917): home page HTTP 200 with title "RPG Simulation Wiki", `main.js` HTTP 200.
- Not run: Node 24 (CI's version; this host has 20), Windows, and any attempt to exploit either flaw.

## Files Changed
- website/package-lock.json

## Completion Summary
Done. cross-spawn is 7.1.2 and webpack-dev-middleware is 7.4.6 in `website/package-lock.json`, so Dependabot alerts #255 and #254 should close once this merges. Not done here: the `frontend/` alert #253 (rpg-planner's ticket).
