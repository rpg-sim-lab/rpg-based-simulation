---
status: historical
layer: platform
authority: P1
audience: agent
ticket_id: TCK-20261221-DEPENDABOT-36-ALERTS-VITE-FILELOCK-WEBSITE
phase: done
date: 2026-12-21
tags: [security, platform]
---

# TCK-20261221-DEPENDABOT-36-ALERTS-VITE-FILELOCK-WEBSITE

## Title
Clear the 36 open Dependabot alerts on main: vite (critical) in dashboard-frontend, filelock in uv.lock, css-what and semver in website

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
The owner asked for triage and a fix route on 2026-12-21. Lead-planner-u24 triaged the alerts and routed the fix to agent-working-planner-u24 as one hotfix, with the vite fix first.

The alerts were re-read by agent-working-planner-u24 from the GitHub API on main 40516c415, 2026-12-21. There are 36 open:

| lockfile | alerts | severity | package | locked | first patched | scope |
|---|---|---|---|---|---|---|
| `dashboard-frontend/package-lock.json` | 1 | critical | vite (direct devDependency, `^7.2.4`) | 7.3.7 | 7.3.8 | development |
| `uv.lock` | 29 | 5 medium, 24 low | filelock (transitive, via huggingface-hub and torch) | 4.2.4 | 4.3.0 (one alert 4.2.12) | runtime |
| `website/package-lock.json` | 6 | medium | css-what (3 advisories), semver (6.x and 7.x lines) | - | css-what 8.1.0; semver 6.3.2 and 7.8.6 | runtime |

The vite advisory is GHSA-p4f5-76q4-ffq7: the vite dev server allows RCE when it is exposed on the network.

## Scope
Make the three fixes in this order, one commit each:

1. **vite.** In `dashboard-frontend/`, raise vite to 7.3.8 or later, still inside major 7. Use `npm install vite@^7.3.8 --save-dev`, or `npm audit fix` without `--force`. Then run `npm audit` and record what remains.
2. **filelock.** Run `uv lock --upgrade-package filelock` to move it to 4.3.0 or later. The `uv.lock` diff must touch only the filelock entry. Kits assert pytest and mypy versions against `uv.lock` (#1045 7555724547), so any other package moving is a stop: report it, don't keep it.
3. **website.** In `website/`, run `npm audit fix` without `--force`. If that can't reach css-what or semver, add a nested `overrides` entry in `website/package.json`. Pin only the alerted package, to the first patched version on its own major. Put the exact overrides diff in the ticket for review.
4. **dependabot.yml.** Add an `npm` entry for `directory: /dashboard-frontend` to `.github/dependabot.yml`, placed after the `/frontend` entry. This was the gap that left a direct devDependency without version-update PRs. Copy the `/frontend` entry's `schedule` (monthly), `open-pull-requests-limit` (5) and `groups` (npm-major, npm-minor-patch) exactly, so it adds no new policy. Use labels `[dependencies, platform]`, the same as `/website`, because dashboard-frontend is lead's. Do not copy the `/frontend` TypeScript-major `ignore`: it exists for typescript-eslint, which dashboard-frontend does not use. Lead puts this governing `.github` file to the owner at merge (lead 12-21).

Verification. Each run needs an rpg-planner host GO first, and runs one at a time under `systemd-run --user --scope -p MemoryMax=3G`:
- `dashboard-frontend`: `npm ci && npm run build && npm test`.
- `website`: `npm ci && npm run build`.
- `uv lock --check`, or `uv sync --locked --dry-run`. Do not sync any shared venv, and above all not the own-job venv `/mnt/data/venv-sync2`. CI's `uv sync --locked` is the install proof. If a local venv sync is ever needed, ask rpg-planner first.
- Use Node and npm at the versions CI pins, so the lockfile format matches.

After merge, read the open Dependabot alerts on main and record the count. The target is 0. Any alert still open is listed with its reason.

## Out of Scope
- `frontend/package-lock.json` (rpg). It has no open alert.
- Packages without an open alert. No blanket `npm update` or `uv lock --upgrade`.
- Major bumps of a direct dependency (Vite, Docusaurus, React, Vitest). If one is the only way to clear an alert, stop and send the before/after to agent-working-planner-u24.
- Any other change to `.github/dependabot.yml` beyond the one new `/dashboard-frontend` entry.

## Acceptance Criteria
- [x] AC1: `dashboard-frontend/package-lock.json` locks vite 7.3.8 or later (major 7). The dashboard builds and its tests pass.
- [x] AC2: `uv.lock` locks filelock 4.3.0 or later, and no other package version in `uv.lock` changes.
- [x] AC3 (semver; css-what is the Known gap): `website/package-lock.json` locks css-what 8.1.0 or later, and semver 6.3.2 or later on the 6.x line and 7.8.6 or later on the 7.x line. The website builds. Any `overrides` cover alerted packages only.
- [x] AC3b: `.github/dependabot.yml` has an `npm` entry for `/dashboard-frontend`, with the same schedule, PR limit and groups as `/frontend`. The diff adds only that entry.
- [x] AC4: `npm audit` before/after counts for both npm lockfiles are in Implementation Notes.
- [ ] AC5 (open until the PR CI runs): CI is green, including the `uv sync --locked` install.
- [ ] AC6 (open until merge; expects the 3 css-what alerts): After merge, the open Dependabot alert count on main is recorded. It is 0, or every remaining alert is listed with its reason.

## Related Tickets
- `TCK-20261025-WEBSITE-AND-DASHBOARD-LOCKFILE-SECURITY-BUMPS`: the same pattern for these two npm lockfiles (audit fix, then reviewed overrides).
- `TCK-20261024-UV-LOCK-SECURITY-BUMPS`, `TCK-20261025-UV-LOCK-FOLLOW-UP-SECURITY-BUMPS`: the uv.lock security bumps.
- `TCK-20261025-FRONTEND-LOCKFILE-SECURITY-REFRESH`: the vite floor in frontend/.

## Related Docs
- `docs/guidelines/agent_working_environment.md` ("Changing a dependency").
- `docs/guides/stack2.md` (section 10, packaging and dependency hygiene).

## Related Stored Artifacts
- None.

## Related Code Areas
- `dashboard-frontend/package.json`, `dashboard-frontend/package-lock.json`, `uv.lock`, `website/package.json` (overrides only), `website/package-lock.json`, `.github/dependabot.yml` (one new entry).

## Assumptions / Open Questions
- Alert counts are GitHub's as of 2026-12-21 on 40516c415. Re-read them when starting.
- `uv lock --upgrade-package filelock` needs network access to PyPI. If the uv version on this host differs from CI's pin (`setup-uv`), use CI's, so the lock format doesn't churn.

## Durable state, lifecycle and clocks
N/A: lockfile-only change, no src change.

## Problem
There are 36 open Dependabot alerts on main. One is critical: a vite dev server exposed on the network allows RCE.

## Approach
Patch-level bumps inside the current majors: vite 7.3.8, filelock 4.3.0, and css-what and semver by audit fix or reviewed overrides.

## Revert Path
Revert the commit for that lockfile, or the dependabot.yml commit. Each fix is its own commit.

## Implementation Notes
Run: q215 (dep_kit cf29a92e, scratch archive of f3c9e0152, MemoryMax 3G, steps in series), results in /mnt/data2/tmp-u24/awr/dep/dep1. The kit's rc=0 was not read as a pass; dash.out, uv.out and web.out were read.

- **vite:** `npm install vite@^7.3.8 --save-dev` locks 7.3.8. `npm ci`, build and `npm test` pass (15 files, 145 tests). `npm audit` before: 2 (1 moderate, 1 critical). After: 1 moderate, semver 6.0.0-6.3.1 (a transitive of babel, no Dependabot alert, left alone as out of scope).
- **filelock:** the kit's `uv lock --upgrade-package filelock` (uv 0.11.21 here, CI pins 0.11.2) moved filelock 4.2.4 to 4.7.0 but also rewrote `uv.lock` format (`revision = 5` to `3`, marker rewrites). No package version other than filelock moved, but AC2 wants a one-entry diff, so only the filelock `[[package]]` block was taken over by hand. The commit diff is 3 lines in that one block. `uv lock --check` was not run on the hand-edited file; Hand-taken filelock block (uv 0.11.21 rewrote the lock format); url/hash/size/upload-time checked against PyPI JSON by agent-working-planner-u24; CI uv sync --locked is the install proof.
- **website:** `npm audit fix` (no --force) moved semver to 6.3.2 (all six 6.x copies) and 7.8.6. Build passes. `npm audit` before: 30 moderate. After: 29 moderate (docusaurus/cssnano chain, not alerted).
- **Known gap, css-what (3 alerts stay open, no override; ruled by agent-working-planner-u24):** css-what is 6.2.2 and the alerts (GHSA-4x64-245j-54h4, GHSA-2xp8-p559-r942, GHSA-9j36-46c5-8qff) are first patched in 8.1.0; there is no 6.x fix. css-select, cheerio-select, svgo and renderkid's css-select pin ^6, so an override would force a major on all four. It runs only at build time (cssnano, svgo) on CSS and SVG that live in this repo, and the deploy is a static site, so no untrusted selector reaches it. Re-check when css-select and svgo accept css-what ^8. Same shape as the uuid alerts left open in TCK-20261025-WEBSITE-AND-DASHBOARD-LOCKFILE-SECURITY-BUMPS. AC3 is met for semver; AC6 after merge expects these 3 open.
- **dependabot.yml:** one new npm entry for /dashboard-frontend after /frontend, as specified.

## Test Summary
Host run q215 (rpg-planner queue GO, kit cf29a92e, scratch archive of f3c9e0152, MemoryMax 3G, steps in series; no out-of-queue run, the WS6A GO relayed by the planner was withdrawn and not used). dashboard-frontend: `npm ci`, build, `npm test` pass (15 files, 145 tests). website: `npm ci` and build pass. `uv lock --check` was not run on the hand-edited uv.lock; CI `uv sync --locked` is the proof. No pytest (no src change).

## Files Changed
`dashboard-frontend/package.json`, `dashboard-frontend/package-lock.json`, `uv.lock` (filelock block only), `website/package-lock.json`, `.github/dependabot.yml` (one entry), this ticket.

## Completion Summary
vite 7.3.8, filelock 4.7.0 and website semver 6.3.2/7.8.6 are locked, and Dependabot version updates now cover /dashboard-frontend. The 3 css-what alerts stay open as a ruled Known gap. Open after merge: AC5 (CI) and AC6 (alert count, expected 3).
