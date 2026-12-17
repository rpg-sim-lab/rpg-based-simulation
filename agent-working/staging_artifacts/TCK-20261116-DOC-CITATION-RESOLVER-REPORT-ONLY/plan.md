---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY
artifact_type: plan
tags: [ai, governance, testing]
---

# Plan — TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY

Plan stage only. No code until the planner says go. Reviewer: agent-working-planner-u24, relayed by the planner.

## Shape
- One module, `tools/gate_checks/citation_resolver.py` (stdlib plus PyYAML; no import of #1163's files), CLI `python3 -m tools.gate_checks.citation_resolver {docs,comments,ci} [--json] [--root .]`. One test file, `tests/tools/test_citation_resolver.py`, in the existing tools lane (no workflow edit needed to run it).
- Pure functions, in this order: `extract_*` (text to raw spans with a location), `parse_citation` (span to a typed `Citation`), `SymbolIndex` (path to defined names, built lazily with `ast`), `resolve` (`Citation` to a verdict), `report` (verdicts to lines and counts). The tree is read through an injected `Repo` (file list from `git ls-files`, ignored-path test from `git check-ignore --stdin`, file text), so every test runs on a `tmp_path` fixture repo. Nothing is written except stdout and `$GITHUB_STEP_SUMMARY`.
- Exit status is 0 for every finding. A crash inside the resolver prints one `ERROR` line and exits 0; the CI step also ends `|| true`.

## (a) Citation grammar
Extraction takes inline code spans (single or double backticks) outside fenced blocks in Markdown, and every string value in the parity-ledger YAML (loaded with `yaml.safe_load`; location is the entry `id`). A span is a citation only if it starts with a known root (`src/ tools/ tests/ .claude/ .github/ registries/ docs/ frontend/ scripts/ agent-working/`), or is a dotted module name beginning with one of those roots, or is `--flag`, or begins `::`. Spans with a glob character (`* ? [` outside a pytest parameter id), a placeholder (`<`, `{`, `...`) or whitespace beyond a single `path flag` pair are `skipped`, counted, never dead. Markdown link syntax `[l](p)` is not read (that is `test_link_integrity`'s).

| Form | Example | What is checked |
|---|---|---|
| path | `src/engine/serves.py`, `docs/engine/` | exists in `git ls-files`, or as a parent directory of one |
| path::symbol | `src/engine/serves.py::keeps_coin`, `::Cls.method` | path exists and the symbol resolves in that file's AST (see b) |
| path::Class::test | `tests/x/test_a.py::TestA::test_b[param]` | path; `Class` is a class; `test_b` is a def in it; the `[param]` part is stripped, never checked |
| path:LINE or path:L-M | `src/world/calamity.py:80` | the path only; the line is never checked (out of scope). `path::sym:LINE` checks the symbol only |
| module.symbol | `src.core.registries.ItemRegistry` | the longest dotted prefix that is a `.py` file or package `__init__.py`, then the rest as a symbol |
| flag | `--seed`, `tools/x.py --seed` | with a path in the span: an `add_argument("--seed", ...)` call in that file; alone: such a call anywhere in `src/` or `tools/` (index built once) |
| path plus parenthesised symbol (ledger) | `` `src/a.py` (`resolve_move`) `` | the symbol span directly after a path span in the same string attaches to that path; a trailing English tail inside the parentheses is ignored |
| bare `::Class::test` | `::TestX::test_y` | attaches to the nearest preceding path span on the same line; none: class `no_path`, informational, never dead |

## (b) Symbols, nested, decorated, dataclass fields
`SymbolIndex` walks the whole `ast` tree once per file and records, for each name, the set of qualified forms: module-level `def`/`class`/`async def`; `Class.member` for methods, nested classes and class-body `AnnAssign`/`Assign` targets (dataclass fields, enum members, constants); `outer.inner` for functions nested in functions or methods (`outer.<locals>` is not written, the dot form is accepted); module `Assign`/`AnnAssign` constants. Decorators are ignored: a decorated function is an ordinary `FunctionDef` with the same name. A citation `A.B.C` resolves if that qualified form exists; a bare `name` resolves if it is defined at any depth in the file (matching how docs cite: "the function `process_active_contracts`", not its scope). Names that exist only under `if TYPE_CHECKING`/`try` blocks still count (the walk is not scope-pruned). `__all__` re-exports and star imports are not followed: a symbol only re-exported from a file reads dead there, and that is a finding for the owner, listed with the reason `not defined in this file`. `.js`/`.ts` files: path existence only, symbols `unchecked_language`.

## (c) Known class for generated or untracked paths
A path absent from `git ls-files` is classified, in order: (1) `generated_or_untracked` if `git check-ignore` says it is ignored, or it matches a short fixed list written in the module (`data/runs/`, `reports/`, `graphify-out/`, `agent-working/agent-monitoring/data/`, `*.db`, `*.sqlite`, `.venv/`, `__pycache__/`); (2) otherwise `dead_path`. Class 1 is listed on its own, counted on its own, and never merged into the dead rate: nothing is suppressed. A path whose directory exists but file does not is `dead_path` with the nearest existing parent printed. Symbols are only checked once the path resolves; a dead path never also produces a symbol line.

## (d) Output
Deterministic (sorted, no clock, the pinned HEAD SHA first). Text:
```
citation resolver  head <sha>  mode docs  (report-only: exit 0)
DEAD_PATH    docs/engine/x.md:42  `tools/gone.py`  (nearest existing parent: tools/)
DEAD_SYMBOL  docs/mechanics/y.md:7  `src/a.py::Gone`  (not defined in this file)
GENERATED    docs/engine/z.md:9  `reports/out.json`  (ignored by git)
-- per document: doc | citations | resolved | dead_path | dead_symbol | generated | skipped | no_path
-- per area: area | citations | path-exists % | dead_path | dead_symbol | generated | skipped
-- total ...
```
`--json` prints the same as one object. In CI the per-document table (documents with at least one finding, sorted by dead count, top 50) goes to `$GITHUB_STEP_SUMMARY`; the full text goes to the job log. `comments` mode prints the same lines for `src/` and `tools/` with `path:line` of the comment or docstring.

Comment mode: Python files in `src/` and `tools/` are read with `tokenize` (COMMENT tokens, each with its line) and `ast` (module, class and function docstrings, with the docstring's start line). Pointers there are not always backticked, so the pattern is a root-prefixed path token ending in a file extension or `/`, optionally followed by `::symbol` or `:LINE`, found in the comment text; the same resolution rules apply. A string that is not a docstring is not read. Files with a syntax error are listed once as `UNPARSED` and skipped.

Baseline (AC3): printed twice at the build commit, next to the designer's db6b4579d figures and never in place of them: (i) "designer mode": backticked paths with the designer's own rule (section 6 of docs_truth_plan: the listed roots, optional `:line`, no glob, `docs/**/*.md` except archive, against `git ls-files` and parent directories), so the 5.4% / 1.4% / 0.5% / 5.8% numbers can be compared like for like; (ii) the resolver's own rates with the generated class split out, and symbol results, which the designer discarded. Comment pointers: the same two columns against 302 cited / 9 dead (3.0%).

## (e) Workflow diff (governing; relay via lead-planner before commit)
New file `.github/workflows/citation-report.yml`; no existing workflow is edited (`test.yml` untouched, `pr-body-lint.yml` untouched, because that job sparse-checks-out two files and widening it changes a job others rely on):
```yaml
name: Citation report
# TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY: report-only. Never fails, never required, not a needs: of any job.
on:
  pull_request:
    types: [opened, synchronize]
    paths: ["docs/engine/**", "docs/mechanics/**", "docs/parity_ledger/**", "docs/world_rules/**",
            "docs/guidelines/intentional_divergences.md", "src/**", "tools/**",
            "tools/gate_checks/citation_resolver.py", ".github/workflows/citation-report.yml"]
permissions:
  contents: read
concurrency: { group: "citation-report-${{ github.ref }}", cancel-in-progress: true }
jobs:
  citation-report:
    name: "Citations (report-only)"
    runs-on: ubuntu-latest
    continue-on-error: true
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with: { persist-credentials: false }
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d # v10.4.0
        with: { version: "0.11.2", python-version: "3.13", activate-environment: true, enable-cache: true }
      - run: uv sync --locked --no-install-project --no-group lint
      - name: Resolve citations
        run: python3 -m tools.gate_checks.citation_resolver ci || true
```
Both actions are the SHAs `test.yml` already pins. `continue-on-error` plus `|| true` plus exit 0: three independent reasons it cannot turn a PR red. It is not added to the `close-check` `needs:` list. The `paths:` filter keeps it off PRs that touch neither the set nor the resolver, so an M1 PR that only edits `src/` gets one extra green informational job and nothing else. Open point for the reviewer: say if `src/**`/`tools/**` should be dropped from `paths:` so that only a doc edit triggers it (the comment mode would then run only on the resolver's own PRs).

## (f) Overlap, settled
`test_link_integrity` reads markdown links in the mandatory-document manifest, `.md`/`.json` targets only; the resolver reads backticks and ignores link syntax. `doc_drift.py` reports staleness from evidence fields and git history; the resolver reports existence. No shared code and no duplicate finding. Neither is edited. `docs_search.py` is likewise untouched.

## Order of work (after go)
1. Fixtures and the scope-1 controls (positive: removed symbol flagged; negative: nested function, decorated function, dataclass field present, not flagged), written and failing. Then the scope-5 comment controls, first among the comment tests. Then the grammar tests.
2. `parse_citation`, `SymbolIndex`, `resolve`, extraction for Markdown, YAML and comments, report.
3. Real-data controls: the three named symbols against the real tree (three files), and the KGMCP positive control from the designer's section 6 (`tools/knowledge_gateway_mcp.py` is flagged).
4. Baseline run at the build commit (after the planner clears the full-tree pass: one single-process `nice -n 19` run over `src/` and `tools/` Python, about 3,800 files, once for comments and flags, and once more if the commit changes). Record it in the ticket's Test Summary and in a stored artifact next to the designer's figures.
5. The workflow file goes to the owner through lead-planner as the exact text above, then is committed only after that relay.
6. Docs: `docs/guides/delivery_process.md` gets a short "Citation report" paragraph; hand close, standard tier.

## Scope guards
Reads, never edits, `docs/engine`, `docs/mechanics`, `docs/parity_ledger`, `intentional_divergences.md`, `docs/world_rules`, `src/`. Does not touch #1163's files or any open M1 branch file. Dead citations are findings for their owners (the baseline artifact lists them by owning area); nothing is fixed. No blocking mode, no line-number resolution, no comment rewriting. If the code stage finds the AST pass too slow for CI's 10 minutes, the job is cut to docs mode on PRs and comments mode moves to a manual run: a change reported to the reviewer, not made silently.

## Acceptance map
AC1 controls first: `test_positive_control_removed_symbol_is_flagged`, `test_negative_control_nested_decorated_and_dataclass_field_are_not_flagged`, first two tests in the file. AC2: the report test over a fixture tree with a dead and a live citation exits 0 and prints per-document counts. AC3: the Test Summary names the commit and both baseline columns. AC4: the workflow text above, relayed before commit. AC5: `test_comment_positive_control_removed_path_is_flagged`, `test_comment_negative_control_existing_file_and_nested_function_not_flagged`, first among the comment tests.
