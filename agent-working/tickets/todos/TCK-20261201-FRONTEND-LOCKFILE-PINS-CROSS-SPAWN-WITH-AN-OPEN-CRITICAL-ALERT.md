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
The frontend lockfile pins cross-spawn 7.0.6 (critical alert #253) and minimatch 11.0.5 (high alert #257)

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

- 2026-12-03 amendment (owner, #1045 7366097029: "route the dependabot alerts to a planner"; one ticket for both open alerts): alert #257, minimatch, GHSA-cf2h-pxjq-68xw, high, vulnerable >= 11.0.0 and <= 11.0.6, fixed in 11.0.7. It is in frontend/package-lock.json, dev, transitive. The advisory describes quadratic compile time on long wildcard patterns (relayed; not read by me).
- INSPECTED on main 848448ed3 (lockfile read with json, executed): cross-spawn 7.0.6, dev, required by eslint ^7.0.6. minimatch 11.0.5, dev, required by eslint ^11.0.5, @eslint/config-array ^11.0.5 and @typescript-eslint/typescript-estree ^11.0.1. frontend/package.json already carries `"overrides": {"minimatch": "^11.0.1"}`, from TCK-20261109-FRONTEND-LINT-TOOLING-PULLS-A-MINIMATCH-OPEN-TO-GLOB-DOS.

## Scope
1. A lockfile-only bump of cross-spawn to >= 7.1.1 (7.1.2 is what npm resolves in 7.x) (it is inside the ^7.0.6 range, so package.json shouldn't change). If the resolver needs anything else to move, say what and why.
2. minimatch to >= 11.0.7. Raise the existing override in frontend/package.json from `^11.0.1` to `^11.0.7`, so that a later lock regeneration can't resolve back below the fix, then update the lock. This is the one package.json change.
3. Check, run like CI's frontend job (test.yml: `npm ci`, `npx vitest run`, `npm run build`) under systemd-run MemoryMax=3G, plus `npm run lint`, because both packages are eslint's:
   - `npm ls cross-spawn minimatch` shows only fixed versions;
   - `npm audit` lists neither;
   - the lockfile diff touches only these entries; anything else moved is named with its reason.
   Alerts #253 and #257 close after the merge.

## Out of Scope
- Any other dependency, package.json ranges other than the minimatch override, src/, the website lockfile, venv-sync2 (frozen by #715 7299932380; npm only here).

## Acceptance Criteria
- No cross-spawn < 7.1.1 and no minimatch < 11.0.7 in frontend/package-lock.json; vitest, build and lint pass locally; CI green; alerts #253 and #257 closed.

## Related Tickets
- TCK-20261025-FRONTEND-LOCKFILE-SECURITY-REFRESH, TCK-20261109-FRONTEND-LINT-TOOLING-PULLS-A-MINIMATCH-OPEN-TO-GLOB-DOS (the same shape, done)
- overlap scan: search_docs and a text search of todos for cross-spawn and dependabot. Nothing open covers it.

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- frontend/package-lock.json, frontend/package.json (the minimatch override only)

## Assumptions / Open Questions
- Timing (lead, 2026-12-03): after the trace v3 run (S9 #1045 7365286868) ends. No npm install, build or test while it runs. Its own small PR, since it closes open security alerts.

## Durable state, lifecycle and clocks
- None.

## Problem
Two dev-only transitive packages in the frontend lockfile (eslint's) have open alerts: cross-spawn (critical) and minimatch (high).

## Approach
Raise the minimatch override to ^11.0.7, then `npm update cross-spawn minimatch --package-lock-only` in frontend/, then check the diff and run CI's frontend steps plus lint.

## Revert Path
Revert the lockfile and package.json change (one commit).
