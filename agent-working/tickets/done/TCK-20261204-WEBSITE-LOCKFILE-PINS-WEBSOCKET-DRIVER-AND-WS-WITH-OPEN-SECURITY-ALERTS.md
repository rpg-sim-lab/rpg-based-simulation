---
status: historical
layer: website
authority: P1
audience: agent
ticket_id: TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS
phase: done
date: 2026-12-04
tags: []
---

# TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS

## Title
The website lockfile pins websocket-driver, ws, http-proxy-middleware and terser versions with 10 open security alerts (1 critical)

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Request Summary
Filed by rpg-planner per the owner's routing (#1045 7372634744: "rpg-planner + lane C"). Ten open Dependabot alerts, all in website/package-lock.json (read via the alerts API on 2026-12-04, executed):
- websocket-driver: #261 (critical, < 0.8.0), #260 and #262 (high, < 0.8.0), #265 and #266 (high, < 0.8.1), #267 (high, < 0.8.2). Patched in 0.8.2.
- ws: #258 (high, 7.x < 7.5.14), #259 (high, 8.x < 8.23.0).
- http-proxy-middleware: #264 (high, >= 0.8.0 < 2.0.12).
- terser: #263 (medium, 5.x < 5.51.3).
website/** is the ubuntu lead-planner's path; the owner routed this fix to rpg-planner and lane C, on the same path as #1050 (TCK-20261201-FRONTEND-LOCKFILE-PINS-CROSS-SPAWN-WITH-AN-OPEN-CRITICAL-ALERT).

## Scope
- Raise each package to a patched version, by a lockfile update where the parent range allows it, else by package.json overrides (minimal, each with a comment naming the alert).
- The website build (and any website test) passes; npm audit is clean for these alerts.

## Out of Scope
Any other website change. Major upgrades of the direct dependencies beyond what the fix needs.

## Acceptance Criteria
1. All 10 alerts are fixed by the lockfile (each package at or above its first patched version), shown by npm ls and npm audit output.
2. The website build passes, and any website test passes.
3. Any override is minimal and commented with its alert numbers.

## Related Tickets
TCK-20261201-FRONTEND-LOCKFILE-PINS-CROSS-SPAWN-WITH-AN-OPEN-CRITICAL-ALERT (#1050, the same path); TCK-20261025-WEBSITE-AND-DASHBOARD-LOCKFILE-SECURITY-BUMPS; TCK-20261108-WEBSITE-DEV-SERVER-PULLS-A-UUID-WITH-AN-OPEN-SECURITY-ALERT.

## Related Docs
None.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261201-FRONTEND-LOCKFILE-PINS-CROSS-SPAWN-WITH-AN-OPEN-CRITICAL-ALERT/ (if present).

## Related Code Areas
website/package.json; website/package-lock.json

## Assumptions / Open Questions
These are likely dev-server or build-time dependencies (websocket-driver and ws via the dev server's sockjs/webpack-dev-server). Confirm with npm ls.

## Durable state, lifecycle and clocks
None.

## Problem
The website lockfile pins vulnerable transitive versions.

## Approach
Lockfile update or minimal overrides, then build plus audit.

## Revert Path
Revert the PR (package.json and package-lock.json only).

## Implementation Notes
- websocket-driver needs an override: sockjs 0.3.24 (its latest release) asks `^0.7.4`. `"websocket-driver": "^0.8.2"` is a top-level override (covers sockjs and faye-websocket); a top-level `"//"` key in website/package.json names alerts #260 #261 #262 #265 #266 #267, this ticket and the reason (JSON has no comments; planner-approved form). websocket-extensions moves with it (0.8.x needs >= 0.2.0).
- ws (both copies), http-proxy-middleware and terser move lock-only inside their parents' ranges.
- Lock splice (planner ruling, as in #1050): `npm update ws http-proxy-middleware terser websocket-driver websocket-extensions --package-lock-only` (npm 11.6.1, node v24.10.0) moved the 6 target entries and also set `peer: true` on 27 unrelated entries (npm-writer churn, no version change). Only npm's 6 resolved target entries were copied by script onto main's lock; the result differs from npm's own lock only in those 27 flags. npm's full lock is kept outside the repo: /mnt/data2/rpg-measure/website_bump/lock_npm_update_full.json.
- Resolved versions: websocket-driver 0.8.3, websocket-extensions 0.3.0, ws 7.5.14 and 8.23.1, http-proxy-middleware 2.0.12, terser 5.51.4.

## Test Summary
Executed under systemd-run MemoryMax=3G (planner HOST GO), outputs in /mnt/data2/rpg-measure/website_bump/:
- Main's lock (stage 1): `npm ci` rc 0; sockjs echo smoke PASS on websocket-driver 0.7.5; `npm audit` 21 vulnerabilities (1 critical, 19 high, 1 moderate), packages http-proxy-middleware, terser, websocket-driver, ws.
- The fix (stage 2, lock sha256 2fc1f274): `npm ci` rc 0; `npm ls` shows every websocket-driver path at 0.8.3, ws 7.5.14 and 8.23.1, http-proxy-middleware 2.0.12, terser 5.51.4; `npm audit` found 0 vulnerabilities; sockjs echo smoke PASS on websocket-driver 0.8.3; `npm run build` with deploy-docs.yml's env rc 0, "[SUCCESS] Generated static files in \"build\"."
- The website has no test script; the build and the smoke (sockjs_ws_smoke.js sha256 7a140f41, outside the repo) stand in for it.

## Files Changed
- website/package.json (overrides: websocket-driver ^0.8.2; a top-level "//" note)
- website/package-lock.json (the 6 target entries)

## Completion Summary
All 10 alerts (#258 to #267) are fixed in website/package-lock.json: websocket-driver 0.8.3 by a commented override (sockjs's latest still asks ^0.7.4), and ws, http-proxy-middleware and terser by lock-only moves. npm audit is clean, the build passes and the dev server's sockjs websocket path echoes on 0.8.3. The alerts close after the merge.
