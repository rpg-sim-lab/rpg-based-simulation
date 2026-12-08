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
