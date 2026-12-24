---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS
artifact_type: test_plan
date: 2026-12-24
tags: []
---

# Test plan

Written at close, not before the work.

| criterion | proof | state at close |
|---|---|---|
| unique names, removed from `KNOWN_OFFENDERS`, guard green | `rpg_light.sh` on the name guard and the tools tests that read the changed files | 172 passed |
| passed and skipped counts per CI job equal main's last green run | per-job table from the PR's CI | not run yet |
| every cited test path in the ledger and engine docs resolves | each `tests/…py` path cited there checked with `git cat-file -e` on main and on the branch | not met as written: 25 paths do not resolve, the same 25 as on main |

The renamed unit, integration and perf tests are not run locally (`rpg_light.sh` covers `tests/tools` and `tests/static` only); CI runs them.
