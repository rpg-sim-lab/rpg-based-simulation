---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-WORKERS-RUN-THE-CODE-HEALTH-CHECK
phase: done
date: 2026-12-27
tags: [process-improvement, agent-monitoring]
---

# TCK-20261227-WORKERS-RUN-THE-CODE-HEALTH-CHECK

## Title
Workers on both hosts run the CI code health check and import check themselves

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
files 7; src 0; layers 1

## Request Summary
Finding of lead-planner-u24, 2026-12-27: after ubuntu ticket 2 the planner had to split 5 functions over the health limits, because its worker could not run the check. u24 has the same gap. Added the same day at the ubuntu lead's request: the import check of the same CI job, after #1446 went red on it.

## Scope
Two exact commands, `codebase.health check` and `codebase.structure.import_contracts ci`, in the worker rules and in the allow list of every worker role, the guide line, the test of the rules.

## Out of Scope
Any other `codebase.health` subcommand (they change the baseline); the limits themselves; the generated phase list the planner also had to rebuild.

## Acceptance Criteria
1. The rules of both hosts name both checks and every worker role of that host is allowed to run them (test).
2. Only `check` and `ci` are allowed, not the subcommands that write a baseline or the generated import block.

## Related Tickets
TCK-20261227-UBUNTU-WORKERS-CAN-CHECK-TYPES

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
registries/headless/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
registries/headless/limits.yaml:19 named ruff, tests and types but not the health check that blocks in CI, so a worker could not see a function over the limits. The import check, blocking in the same job, was missing too.

## Approach
The check reads the whole tree in about 4 s with 230 MB, so it needs no queue and no script: the worker calls it in its worktree like ruff. The rule text tells it to fix its change and never the baseline. The import check takes the form CI runs (`ci`), not `report`: both fail on a broken contract, but only `ci` also fails on an out-of-date generated block or a stale ignored import.

## Revert Path
Revert the commit; workers then report without the health check again.

## Implementation Notes
Written by the planner by hand. The duplicate-code part needs Node packages and says "could not run" inside the sandbox; it only reports and does not fail the check, in CI either.

## Test Summary
Light script: 349 passed (eight tools test files) before the import check was added, 280 passed (the four that name the worker settings, limits or guide) after it. Tried on u24 in a sandbox with a read-only home folder and the workers' own Python: rc 0 on a clean tree, rc 1 naming a deliberately bad function, 3.5 s, 230 MB. Import check in such a sandbox: rc 0 on a clean tree, rc 1 naming a deliberately wrong import, under 1 s, 52 MB; it writes only its own cache folder, which `end` already accepts. Known gap: not tried on ubuntu, and no real worker has used it yet.

## Files Changed
- `registries/headless/limits.yaml` and the four role files in `registries/headless/`
- `docs/guides/cross_session_messages.md`
- `tests/tools/test_session_headless_runs.py`

## Completion Summary
A worker sees functions over the health limits and forbidden imports before it reports, on both hosts.
