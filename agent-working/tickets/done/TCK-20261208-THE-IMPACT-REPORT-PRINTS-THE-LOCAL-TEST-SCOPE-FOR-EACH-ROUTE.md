---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE
phase: done
date: 2026-12-08
tags: [testing, delivery]
---

# TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE

## Title
The impact report prints the exact local test scope for each delivery route, as a script rule

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
The owner adopted size-based delivery routes (#1045 7506452892, answers to ask 7506417623; route design v2 sha 5dec0661…85d5). Until a script exists, seats apply the local test scope by hand (owner Q1). This ticket builds that script, so the scope is reproducible and is not an LLM judgement.

The evidence is lead-planner-u24's history study (`/mnt/data2/tmp-u24/delivery-routes/history_report.md`, sha256 1c49e7cad907…):
- Small src PRs almost never fail first on behaviour tests: 1 of 37 first-fails.
- Q8: the set {repo-artifact + source-scan + golden tests, mypy gate, code health} catches the first CI red in 36/107 = 34% of small PRs. That meets the owner's 1-in-3 break-even, when it runs after merging current main.
- Real local test reds were all in folders PR CI runs. Local full sweeps duplicate PR CI (median ~9 min wall, 15 runs, 12-08).

`tests_importing()` alone misses these sets. Source-scan tests import nothing they check. Golden tests reach the changed module transitively. An S2a name match gave 0 exact hits out of 71 slow files.

## Scope
Extend `tools/test_architecture/impact_report.py`:
1. `--route r0|r1|r2|r3` and `--format paths`. The output is the exact sorted list of test paths plus the T commands, with no truncation (`MAX_TESTS_LISTED` does not apply to this format). Each path names the set or sets that picked it.
2. Sets, applied per route (owner 7506452892):
   - **R0** (docs, ticket and agent-working-only change): the generators' `--check` commands (`tools/generate_registry.py --check` and each generated view), plus `tools/validate_frontmatter.py` and `tools/ticket_field_values.py` on the changed files. No test files.
   - **R1**: R (repo-artifact: test names with real corpus, no_drift, up_to_date, in_sync or `_pinned`; census pins such as `test_mechanism_registry_completeness_check`; content regex `REPO`), S (source-scan), G (golden/pinned), I (changed test files + `tests_importing(changed src/tools modules)`), all not-slow; plus T.
   - **R2**: R1 plus the changed modules' domain trees, not slow (the ownership map in `core_rpg_report`).
   - **R3**: prints `full-path` (today's full path) and the named-world slow corpus file for a value change, with the reason.
   - **T** (any `.py` change), exactly as CI runs them:
     - `python3 -m codebase.gates.mypy_gate`
     - `python3 -m codebase.health check --summary-for <changed list>`
     - `python3 -m codebase.structure.packages validate`
     - `python3 -m codebase.structure.import_contracts ci`
3. Move the heuristic regexes in from `/mnt/data2/tmp-u24/delivery-routes/scripts/test_kinds_rx.py` (sha256 426169aa4277de1d…; SCAN, GOLD_NAME, REPO, GOLD_TXT). Each gets fixture tests: a positive and a negative per class.
4. S also matches by AST: string constants starting `src/`, `/ "src"` joins, `rglob("*.py")`, `inspect.getsource`. G also matches tests that read `tests/fixtures/**`.
5. Amend the module docstring contract. Local selection may narrow what a seat runs; CI never narrows. State the known gaps in the output: importlib, `python -c` and subprocess imports; reach only through `tests/helpers` or fixtures; dynamic paths.
6. Print a step-0 reminder: merge current `origin/main` first. The script itself runs nothing.

## Out of Scope
- The router that picks the route (agent-working-planner-u24's track). This tool takes the route as input.
- Any change to CI (`test.yml`). PR CI stays the full not-slow sweep.
- The `pinned_behaviour` marker (TCK-20261208-GOLDEN-AND-PINNED-BEHAVIOUR-TESTS-CARRY-A-MARKER-AND-A-GUARD).
- Running the scope. Timing comes in a separate short S9.

## Acceptance Criteria
- [x] AC1: `--route` and `--format paths` print a deterministic, sorted, untruncated list. The same tree and changed paths give byte-identical output (tested).
- [x] AC2: each of R, S, G and I has fixture tests with positive and negative cases. R0 prints only the generator checks and the two validators.
- [x] AC3: T prints CI's exact commands. A test parses `test.yml`, so a CI command change turns the test red.
- [x] AC4: the docstring contract is amended (local narrows, CI never does) and the known gaps appear in the output.
- [x] AC5: on the S2a change set, the R1 output includes `test_perceived_places_have_one_reader` (S), `test_live_signal_golden` and `test_event_extractor_characterization` (G). Inspected against the branch's file list.
- [x] AC6: a timing S9 (short) is asked through the lead once the tool exists. The measured R1 wall time on this host at `-n 1` is recorded here, in place of the 15–25 min estimate.

## Related Tickets
- TCK-20260930-TEST-IMPACT-REPORT-V0 (the tool this extends)
- TCK-20261208-GOLDEN-AND-PINNED-BEHAVIOUR-TESTS-CARRY-A-MARKER-AND-A-GUARD
- TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT

## Related Docs
- `docs/plans/test_architecture/reference/architecture_design_notes.md` §4 (C2 change impact and test selection)
- `docs/plans/test_architecture/reference/current_test_system_overview.md` §8
- `docs/guides/delivery_process.md` (its text changes are separate owner asks)

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20260930-TEST-IMPACT-REPORT-V0/`

## Related Code Areas
- `tools/test_architecture/impact_report.py`
- `tools/test_architecture/core_rpg_report.py`
- `tools/gate_checks/ci_workflow_test_coverage.py` (AST slow-marker predicate)
- `.github/workflows/test.yml` (read only)

## Assumptions / Open Questions
- Route boundaries are the router's. This tool trusts its `--route` input.
- The file counts are from 12-08 main: S about 239–282, G about 42–112, R about 201, of 2,260–2,463 test files. They will move.

## Durable state, lifecycle and clocks
None. A read-only report.

## Problem
Seats choose local test scope by judgement, and it is not reproducible. The cheap checks that cause most first CI reds are not selected by the import rule.

## Approach
One script turns a route and a changed-path list into an exact test list and a command list. It uses AST and regex classes, with tests, and amends the tool's no-narrowing contract.

## Revert Path
Revert the tool change. Seats return to applying the scope by hand.

## Implementation Notes
- New `tools/test_architecture/route_scope.py`; `impact_report.py` gains `--route` / `--format paths` and the amended docstring contract.
- Deviation from Scope 3 and 4 (measured, planner review OK): the `SCAN` and `REPO` content regexes and the `getsource`, `src/` string and `src` join rules were removed because they selected too much. R is the census pin and artifact-like names; S is `rglob("*.py")` walkers; a test naming a changed path is picked. Monitoring data and `docs/REGISTRY.yaml` name nothing; tickets and staging artifacts name their own file only. Each loss is printed as a `gap` line.
- `tests/codebase` and the T commands run in `/mnt/data/venv-ci-lock` (`ROUTE_SCOPE_PYTHON` overrides).

## Test Summary
- AC5 (inspected on the S2a output at b02cde900): `test_perceived_places_have_one_reader` [S], `test_live_signal_golden` [G], `test_event_extractor_characterization` [G,R]. All 8 S2a reds in scope are in r1, the 9 kernel reds in r2; the live anomaly worker flake is outside.
- AC6 (S9 #1045 7539044439, this host, `-n 1`, b02cde900): 41 commands, 0 red, 757 s (12.6 min) plus 12 s to print the scope; r1 = 163 files. mypy 0 new; code health OK (report-only duplicates); packages 0 problems; import contracts 17 kept. The ~10 min target is missed by ~2.6 min, reported as is (owner 12-08). The earlier proof at cdfcd3ebc was 238 files / 19.2 min.

## Files Changed
- `tools/test_architecture/route_scope.py`, `tools/test_architecture/impact_report.py`
- `tests/unit/tools/test_route_scope.py`
- `docs/plans/test_architecture/reference/architecture_design_notes.md`

## Completion Summary
The impact report prints the local test scope for each delivery route. r1 on the branch itself takes 12.6 min, above the ~10 min target.
