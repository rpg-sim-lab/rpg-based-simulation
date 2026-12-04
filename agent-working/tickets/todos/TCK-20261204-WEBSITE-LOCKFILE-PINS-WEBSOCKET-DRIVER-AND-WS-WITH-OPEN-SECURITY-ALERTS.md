---
status: active
layer: website
authority: P1
audience: agent
ticket_id: TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS
phase: open
date: 2026-12-04
tags: []
---

# TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS

## Title
The website lockfile pins websocket-driver, ws, http-proxy-middleware and terser versions with 10 open security alerts (1 critical)

## Status
OPEN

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

## Test Summary

## Files Changed

## Completion Summary
