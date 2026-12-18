---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS
phase: open
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS

## Title
Tests workflow skips the heavy jobs on no-code PRs and on draft PRs

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 2; src 0; layers 1

## Request Summary
Lead finding of 12-18, which the owner OK'd as a speed-up under #1093 7836193209 (items 1 and 2 of the lead's CI list). Data from the last 7 days: 67 PRs merged, 45 of them with no game code; 191 Tests runs, about 2.9 per PR, 40 of them cancelled by a later push. One run takes about 9 min over about 24 contexts, even for a docs-only PR (#1164 ran unit and integration for a roadmap edit). `.github/workflows/test.yml` belongs to the testing domain (`tools/sessions/route.py`), so testing implements this. agent-working-planner-u24 scoped it.

## Scope
1. **No-code skip.** Extend the existing `Changed files (path-filter gate)` job with one more output, `run_code_lanes`. It is false only when EVERY changed path matches a no-code allowlist: `docs/**` except `docs/mechanics/`, `docs/engine/`, `docs/parity_ledger/` and `docs/world_rules/`; `agent-working/**`; `.claude/**`; `registries/{tag,layer}_registry.jsonl`; `*.md` at the repo root except `CLAUDE.md` (check whether any test pins CLAUDE.md before excluding it). Any other path sets it true, including `tools/`, `tests/`, `src/`, `data/`, `config/`, `content/`, `frontend/`, `codebase/`, `Makefile`, `pyproject.toml`, `uv.lock` and `.github/`. On a diff error the gate fails open (true), the same as today.
2. The unit (core/world, gameplay, infra/observability), integration, simulation-quality, scenario and migration jobs gain `needs.changes.outputs.run_code_lanes == 'true' ||` in their `if:`. Registry, static (Architecture / docs / static), Tools a-e / f-z, body-lint, Code health, Type check and close-check still run. A skipped job reports `skipped`.
3. **Drafts.** Add `ready_for_review` to `pull_request: types` (plus the defaults opened, synchronize, reopened). On a draft PR ONLY the heavy simulation lanes skip: unit, integration, simulation-quality, scenario, migration and perf. Tools a-e and f-z, static, lint, Type check and Code health keep running on drafts (lead ruling 12-18). Tooling tickets get their CI test run only through a draft PR (owner #1093 7678196033), so the Tools lanes must stay on. Pushes to `main` and the nightly schedule are unchanged.
4. Document the new output beside the existing path-filter notes in test.yml, and add one line to `docs/testing/` where the other path filters are described.

## Out of Scope
- Branch protection. The required checks are only `Code health` and `Type check` (ruleset protect_branches, read 12-18). Both keep running, so nothing hangs on a skipped job. If the owner later makes a skipped job required, that job needs a reporting stub.
- The delivery_process.md rule (TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED) and the batching check (TCK-20261218-PR-BATCHING-REPORT-CHECK).
- The registry re-sync gate (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 removes the need for it).

## Acceptance Criteria
1. On a PR that changes only `docs/guides/` and `agent-working/` files, the step-2 jobs report skipped, and Code health, Type check, static and close-check run.
2. On a PR that changes one `tools/` or `src/` file, every lane runs as today.
3. On a draft PR, the heavy simulation lanes are skipped and the Tools a-e / f-z lanes run. Marking it ready starts one full run.
4. A diff failure in the gate still runs everything (fail-open). The allowlist regex has a unit test with at least the paths named in Scope (see `tests/tools/` for the existing path-filter regex tests, if any).
5. Measured after a week: runs per PR and minutes per no-code PR, compared with the 2.9 / ~9 min baseline above. This is report-only, and the lead reads it.

## Related Tickets
TCK-20260819-CI-NARROW-PATH-FILTERED-JOBS (the gate this extends), TCK-20260906-CI-FRONTEND-PATH-FILTER, TCK-20261005-CI-SKIP-HEAVY-JOBS-ON-REGISTRY-ONLY-RESYNC.

## Related Docs
docs/testing/migration_ci_lanes.md ("Path-Based Skip Condition"), docs/guides/delivery_process.md.

## Related Stored Artifacts
None yet.

## Related Code Areas
.github/workflows/test.yml (`changes` job and lane `if:` lines).

## Assumptions / Open Questions
- Lead ruling 12-18: drafts skip only the heavy simulation lanes, so the owner rule that tooling tickets test on CI as draft PRs (#1093 7678196033) still holds.

## Durable state, lifecycle and clocks
None. This is CI config only.

## Problem
Every PR runs every lane on every push, docs-only and draft PRs included. That is about 9 min and about 24 contexts per run, about 2.9 runs per PR.

## Approach
One more output on the existing fail-open path-filter gate, and a draft condition on the heavy lanes.

## Revert Path
Revert the test.yml commit. Every lane then runs on every push again.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
