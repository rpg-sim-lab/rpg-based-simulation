---
status: active
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261201-FRONTEND-LOCKFILE-PINS-CROSS-SPAWN-WITH-AN-OPEN-CRITICAL-ALERT
phase: open
date: 2026-12-01
tags: []
---

# TCK-20261201-FRONTEND-LOCKFILE-PINS-CROSS-SPAWN-WITH-AN-OPEN-CRITICAL-ALERT

## Title
The frontend lockfile pins cross-spawn 7.0.6, with an open critical alert

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-01 on the owner's answer "file tickets now" (#715 7299985954). Filing only: it approves no change. The website half is the ubuntu lead's own ticket.

- Dependabot alert #253 (read through the API): cross-spawn, GHSA-ghv9-86vm-4v8m, critical, vulnerable >= 7.0.0 and < 7.1.0, fixed in 7.1.0, frontend/package-lock.json, scope development. As relayed, it is a command injection on Windows when batch files are spawned; I haven't read the advisory. From the ubuntu lead (relayed): Windows-only, fixed in 7.1.0 (7.1.2 newest), fits the parent ranges, no override needed.
- Relayed from the ubuntu lead (not read by me): 7.1.1 also fixes GHSA-w3gc-668g-rf8f (high, Windows-only), because 7.1.0 escaped only commands detected as batch files; the 7.0.6 to 7.1.2 diff is Windows escaping, path lookup and one fd close, and the new prepare script doesn't run on a registry install.
- INSPECTED on main b7ae07560: the lock holds cross-spawn 7.0.6, `"dev": true`, required as ^7.0.6 by one package in the lock; frontend/package.json does not name it. So it is build tooling, not shipped in the page.

## Scope
1. A lockfile-only bump of cross-spawn to >= 7.1.1 (7.1.2 is what npm resolves in 7.x) (it is inside the ^7.0.6 range, so package.json shouldn't change). If the resolver needs anything else to move, say what and why.
2. Check: the frontend CI job (build, typecheck, tests) is green; `npm ls cross-spawn` shows only >= 7.1.1; alert #253 closes after merge.

## Out of Scope
- Any other dependency, package.json ranges, src/, the website lockfile, venv-sync2 (frozen by #715 7299932380; npm only here).

## Acceptance Criteria
- No cross-spawn < 7.1.1 in frontend/package-lock.json, CI green, alert #253 closed.

## Related Tickets
- TCK-20261025-FRONTEND-LOCKFILE-SECURITY-REFRESH, TCK-20261109-FRONTEND-LINT-TOOLING-PULLS-A-MINIMATCH-OPEN-TO-GLOB-DOS (the same shape, done)
- overlap scan: search_docs and a text search of todos for cross-spawn and dependabot. Nothing open covers it.

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- frontend/package-lock.json

## Assumptions / Open Questions
- Timing (proposed): after the act-proposal strip's PR merges, as its own small PR or riding the next PR on the track. It affects no simulation run.

## Durable state, lifecycle and clocks
- None.

## Problem
A dev-only transitive package in the frontend lockfile has an open critical alert.

## Approach
Lockfile-only bump to >= 7.1.1.

## Revert Path
Revert the lockfile change.
