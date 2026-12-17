---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY
artifact_type: investigation
tags: [ai, governance, testing]
---

# Investigation — TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY

Read-only. Sources: the ticket; `agent-working/stored_artifacts/sdlc-decisions/docs_truth_plan.md` (sections 4 to 7); a light `grep -c` over the authoritative set at origin/main d7d6e8243; `tests/docs/test_doc_integrity.py`; `tools/gate_checks/doc_drift.py`; `.github/workflows/pr-body-lint.yml` and the `close-check` job of `test.yml` (read only). No full-tree AST pass has been run: that waits on the planner's word.

## The set
- Authoritative set: 198 tracked files under `docs/engine`, `docs/mechanics`, `docs/parity_ledger` (YAML), `docs/world_rules`, plus `docs/guidelines/intentional_divergences.md`. Comment scope: `src/` (912 `.py`) and `tools/` Python.
- Citation forms present in that set (counts of matching backticked spans, not unique): `path.py::symbol[::member]` 214; `path.py:LINE[-LINE]` 177; `path` with any extension about 1,846; dotted `module.Symbol` 3; `--flag` 43; bare `::Class::test` fragments with no path (seen in engine docs); directory paths ending `/` (90).
- Parity ledger cites in YAML string values, usually `` `src/x.py` (`symbol`) ``: a path span followed by a parenthesised symbol span. `test_path` is a plain (unbackticked) field and is out of the backtick grammar; it already has a parity checker.

## Why the designer's symbol check failed its controls
Not reproduced here (their note says the cause was not found). The three names that were falsely missing, `WorldState`, `AdventureDecisionPhase` and `process_active_contracts`, are the three cases in the ticket's negative control: a dataclass-like class with fields, a class with decorated or nested members, and a function reached through nesting or a decorator. A line-regex over `def`/`class` lines misses names defined in indented scopes and ones whose `def` line follows a decorator or sits in a multi-line signature. The resolver parses with `ast`, so it sees all of those. At code stage the three names are resolved once against the real tree as a real-data control (three files; light).

## Overlap
- `tests/docs/test_doc_integrity.py::test_link_integrity`: markdown links `[label](path)` in the manifest's mandatory documents, existence only, and it asserts only for `.md`/`.json` targets. It never reads backticks. No shared code; the resolver skips markdown link syntax so nothing is counted twice.
- `tools/gate_checks/doc_drift.py`: does the doc's own evidence-field and staleness report from `git show <sha>` pins. It does not resolve citations. The resolver borrows its pinning habit (read the working tree of the CI checkout, print the SHA first) and its excluded-class idea, and shares no code.
- `tools/gate_checks/docs_search.py` also searches docs for symbols: not a resolver, no overlap.
- #1163's dead-path counting (`tools/search/doc_classification_list.py` and others): untouched; a later ticket may reuse it once #1163 merges.

## Workflow facts
- `pr-body-lint.yml` sparse-checkouts two files and runs on `opened/edited/synchronize`. The resolver needs the whole tree (git ls-files, `src/`), so it does not fit there without widening that job's checkout, which would change a job other people rely on. A new file is the smaller change.
- `test.yml` is out of bounds (testing-planner's). The `close-check` job shows the CI Python setup to copy: `actions/checkout` (fetch-depth 0), `astral-sh/setup-uv` pinned by SHA, `uv sync --locked --no-install-project --no-group lint`.
