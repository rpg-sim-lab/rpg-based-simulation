---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY
artifact_type: test_plan
tags: [ai, governance, testing]
---

# Test Plan — TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY

Scoped to `tests/tools/test_citation_resolver.py` (new). Every test builds a fixture repo under `tmp_path` and passes it through the injected `Repo`; nothing reads the real tree except the two real-data controls, which resolve three named symbols and one dead path. No heavy run: the real-tree baseline is a separate recorded step, taken only after the planner clears a full-tree pass.

## Order in the file (binding)
1. `test_positive_control_removed_symbol_is_flagged`: a doc citing `src/a.py::Gone`, file exists without `Gone`: `DEAD_SYMBOL`.
2. `test_negative_control_nested_decorated_and_dataclass_field_are_not_flagged`: fixture `src/a.py` with a nested function (`outer.inner`), a decorated function, a `@dataclass` with a field; citations `src/a.py::inner`, `src/a.py::outer.inner`, `src/a.py::decorated`, `src/a.py::Rec.field`: none flagged. Modelled on `WorldState`, `AdventureDecisionPhase`, `process_active_contracts`.
3. The scope-5 comment controls, first of the comment tests: `test_comment_positive_control_removed_path_is_flagged` and `test_comment_negative_control_existing_file_and_nested_function_not_flagged`.
4. Grammar, one test per row of the plan's table, plus: a glob, a placeholder and a markdown link are skipped; a fenced block is not read; a span inside a double-backtick pair is read.
5. Symbols: method on a class, nested class, enum member, constant, async def, symbol under `if TYPE_CHECKING`; re-export only: flagged `not defined in this file`; a `.js` path: path only.
6. Paths: a file, a directory, a dead path with the nearest parent printed, a gitignored path (`GENERATED`, listed separately, not in the dead count), a path whose directory exists but file does not.
7. Line numbers: `path:73-74` checks the path only; `path::sym:80` checks the symbol only; a line beyond the file's length is not flagged.
8. Flags: `--seed` defined by `add_argument` in a fixture file resolves; absent: flagged; `tools/x.py --seed` checks that file only.
9. Pytest ids: class and method resolve; `[param]` stripped; a missing method flagged; a bare `::TestX::test_y` attaches to the preceding path on its line, and with none is `no_path`, never dead.
10. YAML ledger: `` `src/a.py` (`resolve_move`) `` attaches the symbol; a `test_path` plain field is ignored.
11. Comments: `#` comment and docstring pointers; unbackticked path; a string literal that is not a docstring is not read; a file with a syntax error prints `UNPARSED` once and the run continues.
12. Report: per-document and per-area counts add up; output is byte-identical on a second run and under a shuffled file order; `--json` carries the same numbers; exit code 0 with findings, with an unreadable file, and when `SymbolIndex` is made to raise (prints `ERROR`, still exit 0).
13. Baseline helper: the designer-mode counter on a fixture gives the hand-counted rate (guards against the baseline differing from the resolver's own count by definition).
14. Real-data controls (the only reads of the real tree, three files and `git ls-files`): `WorldState`, `AdventureDecisionPhase`, `process_active_contracts` resolve; `tools/knowledge_gateway_mcp.py` (the designer's own positive control) is dead or generated-not-present. Marked so a refactor that moves one of the three fails with a clear name, not silently.

## Before any push
`tests/tools/test_agent_working_paths_guard.py`, `tests/tools/test_ci_workflow_test_coverage.py` (a new workflow file must not break it), `tests/integrity/test_no_duplicate_content_blocks.py`, `tests/tools/test_generate_registry.py`; the new test file alone, one scoped pytest at a time while R3a holds the host. `ci_lanes --run` only once the host is free.
