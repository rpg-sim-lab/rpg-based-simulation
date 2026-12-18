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
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 6; src 0; layers 1

## Request Summary
Lead finding of 12-18, which the owner OK'd as a speed-up under #1093 7836193209 (items 1 and 2 of the lead's CI list). Data from the last 7 days: 67 PRs merged, 45 of them with no game code; 191 Tests runs, about 2.9 per PR, 40 of them cancelled by a later push. One run takes about 9 min over about 24 contexts, even for a docs-only PR (#1164 ran unit and integration for a roadmap edit). `.github/workflows/test.yml` belongs to the testing domain (`tools/sessions/route.py`), so testing implements this. agent-working-planner-u24 scoped it.

## Scope
1. **No-code skip.** Extend the existing `Changed files (path-filter gate)` job with one more output, `run_code_lanes`. It is false only when EVERY changed path matches a no-code allowlist: `docs/**` except `docs/mechanics/`, `docs/engine/`, `docs/parity_ledger/` and `docs/world_rules/`; `agent-working/**`; `.claude/**`; `registries/{tag,layer}_registry.jsonl`; `*.md` at the repo root except `CLAUDE.md` (check whether any test pins CLAUDE.md before excluding it). Any other path sets it true, including `tools/`, `tests/`, `src/`, `data/`, `config/`, `content/`, `frontend/`, `codebase/`, `Makefile`, `pyproject.toml`, `uv.lock` and `.github/`. On a diff error the gate fails open (true), the same as today.
2. The unit (core/world, gameplay, infra/observability), integration, simulation-quality, scenario and migration jobs gain `needs.changes.outputs.run_code_lanes == 'true' ||` in their `if:`. Registry, static (Architecture / docs / static), Tools a-e / f-z, body-lint, Code health, Type check and close-check still run. A skipped job reports `skipped`.
3. **Drafts.** Add `ready_for_review` to `pull_request: types` (plus the defaults opened, synchronize, reopened). On a draft PR only the heavy sim lanes from step 2 skip (lead ruling 2026-12-18: owner 7678196033 has tooling tickets test on CI through draft PRs). Tools a-e / f-z, lint, static, Code health and Type check still run on drafts. Pushes to `main` and the nightly schedule are unchanged.
4. Document the new output beside the existing path-filter notes in test.yml, and add one line to `docs/testing/` where the other path filters are described.

### testing-planner additions (2026-12-18, before dispatch; inspected test.yml at main da4a22e3a)
5. **Doc-reading tests keep running.** `Unit · infra / observability` runs `tests/unit/docs` and `tests/unit/tools` (test.yml ~238-250), and those tests read `docs/` and `agent-working/` (for example test_doc_archive, test_route_scope, test_impact_report, test_marker_check). A no-code PR is exactly where they can go red. So on `run_code_lanes == 'false'`, unit-infra still runs, with only those two steps: step-level `if:` on the other steps. A docs-only PR then pays one short lane, not none.
6. **Other doc readers in skipped lanes.** Inventory every test file in a step-2 lane, other than those two dirs, that opens a path under the allowlist (a grep for `docs/` and `agent-working/` literals, excluding the four kept docs dirs; seen 12-18: tests/unit/observability/test_decision_trace_divergence_doc.py, tests/unit/strategic/test_scenario_runner.py, tests/unit/domains/adventure/test_delete_adventure_decision_phase_guards.py). Pin the list in a test.yml comment and run it in that same unit-infra no-code path. A guard test in `tests/architecture/` fails when a test file in a skippable lane names an allowlisted path and is not in that pinned list.
6a. **Scope 6 ruling (testing-planner 2026-12-18, on the implementer's finding).** A literal-regex inventory hits 135 test files in skippable lanes, most of them data references, so it is unusable. Instead:
   (a) `Agent orchestration / codex / replay` keeps running on no-code PRs. It tests process tooling, which reads `agent-working/`, and is not a sim lane. Record it in the job table as "runs on no-code; skips on draft: no".
   (b) For every other skippable lane, pin only tests that read an allowlisted path at runtime. Detection is an AST rule: a string literal (or an f-string or `/`-join whose head literal) starts with an allowlisted prefix and reaches `open`, `Path(...)`, `.read_text`/`.read_bytes`/`.open`, `glob`/`rglob`, `yaml.safe_load`/`json.load` of an opened file, or `os.path.join` in the same function. The guard in `tests/architecture/` uses the same detector, so the pinned list and the guard cannot disagree. Report the resulting count in the PR body. If it is still over ~30 files, stop and ask me before pinning.
   (c) Backstop: every push to main runs every lane (Scope 8). A red on main caused by a no-code PR is triaged like any main red. The docs line from step 4 states this. This is the accepted miss rate (owner #1045 7505730069: good enough and detectable).
7. **Job table.** Classify all 22 test.yml jobs, by exact `name:`, in a table in the PR body and in the docs line from step 4. For each job give: runs / skips on no-code / skips on draft. The jobs step 2 does not name must be decided explicitly: API / CLI / engine / logging, Agent orchestration / codex / replay, Perf / cert / arena, Backend image build, SimQ grade-anchor drift, Frontend (it already has its own filter, so keep that), Code health SARIF. Default for game-code lanes: skip on no-code and on draft.
8. **Event scoping.** The draft and no-code skips apply only when `github.event_name == 'pull_request'`. `push` to main, `schedule` and `workflow_dispatch` always run every lane. `workflow_dispatch` is how CI-only tooling tickets get tested on a feature branch (owner 12-14 CI-instead-of-host ruling), so a dispatch on a draft's branch must stay full.

## Out of Scope
- Branch protection. The required checks are only `Code health` and `Type check` (ruleset protect_branches, read 12-18). Both keep running, so nothing hangs on a skipped job. If the owner later makes a skipped job required, that job needs a reporting stub.
- The delivery_process.md rule (TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED) and the batching check (TCK-20261218-PR-BATCHING-REPORT-CHECK).
- The registry re-sync gate (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 removes the need for it).

## Acceptance Criteria
1. On a PR that changes only `docs/guides/` and `agent-working/` files, the step-2 jobs report skipped, and Code health, Type check, static and close-check run.
2. On a PR that changes one `tools/` or `src/` file, every lane runs as today.
3. On a draft PR the step-2 sim lanes are skipped, Tools a-e / f-z run, and marking it ready starts one full run.
4. A diff failure in the gate still runs everything (fail-open).
4a. On the AC1 docs-only PR, unit-infra runs only its docs, tools and pinned doc-reader steps, and they pass. The architecture guard from Scope 6 has a red unit case: a temp test in a skipped lane naming `docs/guides/x.md` and not pinned.
4b. A `workflow_dispatch` run on a draft PR's branch runs every lane (one run id in the PR body). The allowlist regex has a unit test with at least the paths named in Scope (see `tests/tools/` for the existing path-filter regex tests, if any).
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
- testing-planner 2026-12-18: drift pair. rpg-measure-stage.yml copies rpg-gate-report.yml's setup, not test.yml's, so it is not touched. If test.yml's setup steps change, tell rpg-planner anyway.
- Tooling PRs are opened as drafts so CI can test them before review (owner #1093 7678196033). With drafts skipped, a tooling PR gets its tests only when it is marked ready. The planner marks it ready after review, and a red run means one fix push. The lead accepted this trade in the CI list.

## Durable state, lifecycle and clocks
None. This is CI config only.

## Problem
Every PR runs every lane on every push, docs-only and draft PRs included. That is about 9 min and about 24 contexts per run, about 2.9 runs per PR.

## Approach
One more output on the existing fail-open path-filter gate, and a draft condition on the heavy lanes.

## Revert Path
Revert the test.yml commit. Every lane then runs on every push again.

## Implementation Notes
- Pin list lives in tools/test_architecture/ci_doc_reader_pins.txt (not a test.yml comment) so the guard can read it; test.yml comments point to it.
- Detector result: 16 pinned files (under the ~30 stop line), 56 skippable test roots read from test.yml itself.
- Draft skips key on `run_code_lanes`; Agent orchestration ignores it (6a).

## Test Summary

## Files Changed

## Completion Summary
