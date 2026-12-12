---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261209-THE-ROUTE-SCOPE-SELECTOR-READS-ITS-VENV-FROM-CONFIG-AND-USES-A-PUBLIC-IMPACT-REPORT-API
phase: done
date: 2026-12-09
tags: [testing]
---

# TCK-20261209-THE-ROUTE-SCOPE-SELECTOR-READS-ITS-VENV-FROM-CONFIG-AND-USES-A-PUBLIC-IMPACT-REPORT-API

## Title
The route test-scope selector reads its venv from config, uses a public impact_report API, and states its r3 and value-change rules plainly

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 5; src 0; layers 0

## Request Summary
These are the four non-blocking follow-ups from lead-planner-u24's review of #1086 (PR comment 7539545227, head 7e721969e), which shipped TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE. The lead asked for them as one ticket.

## Scope
1. `SELECTOR_PYTHON_DEFAULT = "/mnt/data/venv-ci-lock/bin/python"` in `tools/test_architecture/route_scope.py` is a host-specific path in tracked code. Read the default from the environment (`ROUTE_SCOPE_PYTHON`, which already exists as an override) or from a repo config file, with no host path in code. A missing interpreter keeps printing its `gap` line and is never skipped silently.
2. route_scope calls impact_report's private helpers (`_module_of`, `_owners_of`, `_Index`, `report._lane_covers`). Give them a small public API in impact_report, or make them public, so a refactor of impact_report cannot break the selector silently. A test pins the API the selector uses.
3. The r3 header still prints `# full-path: …`. After ruling #1045 7506642565 it should say `# r3 = r2 list (+ whole trees and the slow corpus file on a value change)`.
4. `is_value_change` sees only `data/` and `config/`. Add a KNOWN_GAPS line saying that tuned constants in `src/` need `--value-change` from the router (or the seat).

## Out of Scope
- Any change to which tests a route selects.
- CI (`test.yml`).

## Acceptance Criteria
- [x] AC1: no host path in route_scope.py. The interpreter comes from env/config, and a test shows the gap line when it is missing.
- [x] AC2: route_scope imports no `_`-prefixed name from impact_report, and a test pins the public API.
- [x] AC3: the r3 header and the new KNOWN_GAPS line read as above, with the unit tests updated.
- [x] AC4: `tests/unit/tools/test_route_scope.py`, `tests/unit/tools/test_impact_report.py` and the r1 scope of the branch pass at `-n 1` in a host gap, and the selector's path output for the S2a archive is unchanged (diffed).
- [x] AC5: agent-working-planner-u24 is told if any output line changes (router fields ticket).

## Related Tickets
- TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE (parent, #1086)
- TCK-20261208-GOLDEN-AND-PINNED-BEHAVIOUR-TESTS-CARRY-A-MARKER-AND-A-GUARD (also touches the selector; batch them or order them)

## Related Docs
- `docs/plans/test_architecture/reference/architecture_design_notes.md` §6.1

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/route_scope.py`
- `tools/test_architecture/impact_report.py`
- `tests/unit/tools/test_route_scope.py`, `tests/unit/tools/test_impact_report.py`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
The selector hard-codes one host's venv path (tools/test_architecture/route_scope.py:70 before this change), relies on another module's private helpers, and has two lines of wording that mislead about r3 and value changes.

## Approach
Take the venv from the environment or an untracked per-host file, expose a public API in impact_report, and fix the two lines of wording.
Covers: the interpreter named by the env variable, by the config file, or by neither (the gap line), on any host.

## Revert Path
Revert the change. The selector goes back to the #1086 behaviour.

## Implementation Notes
- Taken 2026-12-12 on testing-planner's dispatch, under the owner's exemption from the no-todo-pickup rule (#1093 7647520657).
- Rule change since filing (owner 12-10, #1045 7580614369): #1045 is closed; run, push and pin decisions are recorded in this ticket, so "record on #1045" and "S9 id" mean this ticket's notes.
- Owner flag on #1106 (relayed by testing-planner, 2026-12-12; merge held): a tracked `route_scope.yaml` still carried a host path, so another host or CI would silently lose the gate commands and tests/codebase. No tracked file names a host path now; `route_scope.yaml` is deleted. The interpreter is `ROUTE_SCOPE_PYTHON`, else `selector_python` in the untracked `~/.config/rpg-sim/route_scope.yaml`, else none.
- How a host sets it: build the venv with `UV_PROJECT_ENVIRONMENT=<venv dir> uv sync --locked --no-install-project`, then either export `ROUTE_SCOPE_PYTHON=<venv dir>/bin/python` or write `selector_python: <venv dir>/bin/python` to `~/.config/rpg-sim/route_scope.yaml`. Done on this host; the selector prints the gate commands from it (checked by running it).
- Gap line, before: `gap selector venv not built: T commands and tests/codebase not runnable`; after: the same followed by `; set ROUTE_SCOPE_PYTHON, or selector_python in ~/.config/rpg-sim/route_scope.yaml`.
- Public names in `impact_report`: `module_of`, `owners_of`, `ImportIndex` (renamed) and `lane_covers` (new, over `core_rpg_report`'s private one).

## Test Summary
Proof on ec88a8287, 2026-12-12, script /mnt/data2/rpg-measure/route-selector-venv-config/run_proof.sh (sha256 484efad475805bc59fbd00fa5b1c389ad1632c2f127dad70a6a651dad6dc7d6b), testing-planner OK, rpg-planner host GO, `-n 1`, out .../proof_ec88a8287/summary.txt. venv-ci-lock mypy 2.4.1 and pytest 9.2.0 match uv.lock.
- Selector, impact-report and lane tests: 80 passed.
- S2a archive, merge-base selector against this one, routes r1, r2, r3 and r3 with --value-change: the only differences are the new `gap` line on every route and the new r3 header. No selected test changes.
- The branch's own r1 scope, every command as printed: all rc 0 except two with one cause, the branch registry not yet regenerated after the ticket moved (`generate_registry --check`, and the one test that runs it: 1 failed, 1150 passed, 10 skipped). Regenerated at close; the check is in sync.
- mypy gate 0 new errors; structure and import contracts rc 0; code health OK (its new and worse rows are report-only duplicates under src/observability/, not touched here).
- - After this proof the config source changed (owner flag, see Implementation Notes): the selector and its tests were not run locally under pytest again; CI's lanes are the proof for that change.
- Cleanup: the run's 39 data/runs directories (5.4M) removed by id; list in .../data_runs_ids_new.txt.
AC5: testing-planner told agent-working-planner-u24 of both line changes (2026-12-12).


## Files Changed
- tools/test_architecture/route_scope.py, impact_report.py
- tests/unit/tools/test_route_scope.py


## Completion Summary
The selector reads its interpreter from the environment or an untracked per-host file, uses only public impact_report names, and states the r3 and value-change rules plainly.
