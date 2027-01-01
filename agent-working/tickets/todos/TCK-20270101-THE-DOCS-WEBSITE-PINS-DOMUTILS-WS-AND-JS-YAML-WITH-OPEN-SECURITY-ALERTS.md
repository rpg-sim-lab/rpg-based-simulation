---
status: active
layer: website
authority: P2
audience: agent
ticket_id: TCK-20270101-THE-DOCS-WEBSITE-PINS-DOMUTILS-WS-AND-JS-YAML-WITH-OPEN-SECURITY-ALERTS
phase: open
date: 2027-01-01
tags: []
---

# TCK-20270101-THE-DOCS-WEBSITE-PINS-DOMUTILS-WS-AND-JS-YAML-WITH-OPEN-SECURITY-ALERTS

## Title
The docs website pins domutils, ws and js-yaml at versions with open security alerts

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 2; src 0 lines; layers 0

## Request Summary
Handed to platform by lead-planner on 2027-01-01. Dependabot has 15 open alerts with a fix for website/package-lock.json: domutils #310 to #315 (fixed in 4.1.0), js-yaml #330 (4.3.3), ws #331 to #338 (7.5.16 and 8.23.4).

## Scope
1. `website/package.json`: a top-level override `"domutils": "^4.1.0"`, with the alert numbers and this ticket in the `"//"` note, as for websocket-driver.
2. `website/package-lock.json`: domutils by the override; ws (both copies) and js-yaml move inside their parents' ranges.

## Out of Scope
- html-minifier-terser #322 to #329: no fixed version exists. It minifies pages we write ourselves, at build time only. It is listed here so the alerts are not read as missed.
- Dashboard majors (Dependabot #1197, reviewed there) and the frontend's minimatch alerts.

## Acceptance Criteria
1. `npm ci` and `npm run build` in website/ pass with the Node major that deploy-docs.yml uses (24), and search still gets an index file.
2. `npm ls domutils ws js-yaml` shows no version below the fixed ones.
3. If the build breaks on domutils 4, ship ws and js-yaml without it and record the error here; do not patch a parent package.

## Related Tickets
- TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS (the same kind of change; its lock-splice note)

## Related Docs
None

## Related Stored Artifacts
None

## Related Code Areas
- website/package.json
- website/package-lock.json

## Assumptions / Open Questions
- domutils 4 is ESM only and brings domhandler 6, while its parents (css-select 4 and 5, htmlparser2 6, 8 and 10, cheerio) are written for domutils 2 and 3 and domhandler 4 and 5. That it resolves does not show that it works: only the build does.

## Durable state, lifecycle and clocks
None.

## Problem
The docs site builds with package versions that have known denial-of-service faults. The exposure is small: the build reads our own pages, and ws runs only in the local dev server.

## Approach
One override, and two moves inside existing ranges.

## Revert Path
Revert the commit.

## Implementation Notes
Lock-only probe on 2027-01-01 (npm 9.2.0, nothing installed or built): domutils 4.1.2, ws 7.5.16 and 8.23.4, js-yaml 4.3.3 all resolve; renderkid's own domutils 2.8.0 goes away.

## Test Summary

## Files Changed

## Completion Summary
