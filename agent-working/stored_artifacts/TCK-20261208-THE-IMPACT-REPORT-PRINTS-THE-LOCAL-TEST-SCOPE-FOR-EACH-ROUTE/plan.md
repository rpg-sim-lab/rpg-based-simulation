---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE
artifact_type: plan
tags: [testing, delivery]
---

# Plan

## Shape
New module `tools/test_architecture/route_scope.py` holds the sets and rendering; `impact_report.py` gains `--route` and `--format paths` and delegates. The v0 markdown/json output is unchanged. `--route` and `--format paths` require each other. Exit 0; the script runs nothing and imports no `src`.

## Output (`paths`)
Plain text, sorted, no truncation, no timestamps or absolute paths:
1. `# step 0: merge current origin/main first`
2. `# route rN`, changed paths
3. `test <path>  [R,S,G,I,D]`
4. `cmd <command>`
5. `gap <text>`

## Sets (files `tests/**/test_*.py`, fully-slow files dropped; run line is `pytest -n 1 -m "not slow" <paths>`)
- R: file or test-function name matches `real_corpus|no_drift|up_to_date|in_sync|_pinned`; the `REPO` regex; an explicit `CENSUS_PINS` tuple (`test_mechanism_registry_completeness_check`).
- S: the `SCAN` regex, or AST: a string constant starting `src/`, a `/ "src"` join, `rglob("*.py")`, `inspect.getsource`.
- G: `GOLD_NAME` on the file name, `GOLD_TXT`, or AST: reads `tests/fixtures/**`.
- I: changed test files, plus `tests_importing()` of each changed `src/` or `tools/` module.
- R, S and G are whole-tree sets: they do not depend on the changed paths.

## Routes
- r0: `generate_registry.py --check`; `--check` of the doc-derived views (mechanism capabilities, atlas, wiring-map classdef, priority view, `sessions/generate_agents.py`); `validate_frontmatter.py <f>` per changed docs/ticket/artifact `.md`; `ticket_field_values.py <f>` per changed ticket. No test lines. A `.py` path under r0 prints a warning.
- r1: R, S, G, I, plus T when any `.py` changed.
- r2: r1 plus D, the domain trees (Q1).
- r3: `full-path`, the reason, and the slow corpus file line (Q2).

## T
The four `python3 -m codebase...` commands without `--summary-out`/`--annotate`; before health, `git diff --name-only origin/main...HEAD > <changed-file>`.

## Docstring
v0 report stays recommendation only. The route format may narrow what a seat runs locally; CI never narrows. Known gaps printed: importlib, `python -c` and subprocess imports; reach only through `tests/helpers` or fixtures; dynamic paths; modules outside `src/` and `tools/` (e.g. `codebase/`).

## Open questions for testing-planner
- Q1 (D): a fixed table in the tool, domain -> `tests/unit/` and `tests/integration/` directories (movement; combat incl. `unit/domains/combat_engagement`; progression incl. `unit/domains/progression`, `unit/entity`, `unit/entities`; economy incl. `unit/resource`; quests_guild = `unit/quest`), plus `tests/mechanic_scenarios`; an unowned or substrate module takes the directory mirroring its `src/` package; no match is printed as a gap.
- Q2 (r3): the corpus file is `tests/unit/worldassembly/test_corpus_diversity.py`, printed as "if this change moves a value" (the tool cannot tell).
- Q3 (AC5): is `m1-known-places-carcass-usability` the S2a change set?

## Follow-up plan (after the 029c93423 / 3c3b5f23a runs; for review, not coded)

1. K (owner #1045 7518204695 Q1): r2/r3, any changed path under `src/engine`, `src/domains`, `src/kernel` or `src/observability` adds `test tests/mechanic_scenarios  [K]` and `test tests/integration  [K]` (directory lines; per-file lines under them are dropped). `# set K` header line with the trigger. `src/kernel` does not exist today; kept as ruled.
2. r3 (7506642565): the r2 list; value change (`data/` or `config/` path, or `--value-change`) adds F directory lines (unit, integration, mechanic_scenarios, tools) and the corpus cmd; `full-path` only as a `#` comment. A directory under F replaces its own file lines and K lines.
3. Selector venv (Q2): `SELECTOR_PYTHON = os.environ.get("ROUTE_SCOPE_PYTHON", "<selector-venv>/bin/python")`; T commands and tests/codebase files run with it, other tests with the printed default `python3`. The placeholder is printed literally until platform reports the path.
4. T: `mypy_gate --summary-out <out-dir>/mypy_gate.summary.md`; source-read the other three modules and add `--summary-out` where stdout is empty on a pass; pass rule points at the file.
5. Narrowing R/S: measure first (parse-only script on this branch and the S2a archive: files per pattern, files only that pattern adds, which of the 8 IN reds each reaches), then propose cuts that keep all 8.
6. Run line: one pytest command per CI-like group (the lanes `core_rpg_report.parse_lanes` reads from test.yml) instead of one process over the whole list.
7. Merge current origin/main last.

7 (replaces 6). One pytest `cmd` per group, groups = test.yml's lanes (`parse_lanes`, first lane that covers the file); a selected file no lane covers goes to a group by its top-level `tests/` directory. Each `cmd` names its own files (or its K/F directory), so it runs as printed, without a list file. Router contract: it runs `cmd` lines only, each to its own output, pass = every one rc 0 with a summary; `test` lines stay as the record of what was picked and why (set letters), and are not to be run a second time.

## R/S cuts (measured at e179daead; testing-planner review: OK with one change)

- R = census pin and artifact-like names; S = `rglob("*.py")` walkers. Content mentions, `getsource`, `src/` strings and `src` joins no longer pick a test.
- Path-naming rule: a test whose text names a changed path (or that path without its suffix, or an ancestor directory two or more levels deep) is R when the path is outside `src/`, S inside it. A bare top-level directory never counts; a sibling file's path is not a mention of its directory. "Parent directory" is read as every such ancestor, so `agent-working/tickets` counts for a file under `tickets/inprogress/`.
- Both losses are printed as `gap` lines.
- Selector venv default `/mnt/data/venv-ci-lock/bin/python` (`ROUTE_SCOPE_PYTHON` overrides). It keeps the lint group, unlike CI's test jobs (`--no-group lint`). `tests/codebase` imports the repo through pytest `pythonpath = ["."]` (inspected).

## Cut v2 (after the cdfcd3ebc proof: 238 files, 19.2 min, one red)

Planner ruling, lead OK: `agent-working/agent-monitoring/data/**` and `docs/REGISTRY.yaml` name nothing; paths under `agent-working/tickets/` and `agent-working/staging_artifacts/` name by the exact file only. Printed as a `gap` line.
