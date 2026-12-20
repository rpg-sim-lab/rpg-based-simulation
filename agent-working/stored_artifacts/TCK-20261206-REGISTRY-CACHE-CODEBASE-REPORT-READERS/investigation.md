---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS
artifact_type: investigation
tags: [delivery, process-improvement]
---

# Investigation: codebase report readers and the hybrid default index go through the shared loader

Written at plan stage; nothing run. Read at origin/main 7d3521e06.

## Loader contract (tools/registry_cache.py, shipped in 1a)
`registry_entries(root=None, path=None)`: `path` given reads that file as is; `path` None returns entries from a fresh cache copy and raises `RegistryUnavailable` on any generation failure, never `[]`. `ensure_registry()` returns the cache file path. Readers import it as the top-level `registry_cache` (tools/ on sys.path) so mypy sees one module; `registry_query.py` and `premise_staleness_check.py` already do.

## Caller list (git grep on origin/main)
1. `codebase/reports/code_health_impact.py::load_registry_entries(registry_path=DEFAULT_REGISTRY_PATH)` (l.350). Callers: `build_impact_report` l.459 (passes `repo_root / "docs" / "REGISTRY.yaml"`; the ticket names only the pr_impact_report call, this one is the second) and `pr_impact_report.build_pr_impact_report` l.55 (same argument). `DEFAULT_REGISTRY_PATH` (l.72) has no other user. The CLI `main()` (l.551) reaches it through `build_impact_report`. Make targets: `Makefile` l.504, 513 (`$(ARGS)` only).
2. `codebase/reports/pr_impact_report.py` l.55: the call above; batches one load for all paths and hands `registry_entries=` to `chi.build_impact_report` per path.
3. `tools/hybrid_retrieval.py::load_registry_index(path)` (l.102). Production callers: none. `context_packet_assembler.py` l.32 imports the name and re-exports it (F401); `hybrid_fuse_and_filter` defaults `registry_index=None` to `{}` (l.321). The recovered `load_default_registry_index()` therefore gets no production caller in this ticket: it is the default-path function Phase 2 needs and parent AC1 row 2 asks for. Said here so the reviewer is not surprised.
No test in tests/ calls `load_registry_entries` directly (grep); tests pass `registry_entries=` to the builders, so the default branch is untested today.

## What the reports print when the registry is unavailable (today)
`load_registry_entries` returns `[]` for a missing file, so `required_tests` falls back to naming-convention tests and the text reads "Required tests: (none found via registry or naming convention - verify coverage manually)" with `required_tests_registry_hit_count: 0`. Nothing says the registry was missing. That is the "populated-looking empty section" the ticket forbids.

## Design for the unavailable case
- `load_registry_entries(registry_path=None)`: `None` -> `registry_cache.registry_entries()` (raises `RegistryUnavailable`); an injected path is read as today (missing file -> `[]`, the old contract, same as `premise_staleness_check` keeps for an injected path).
- `build_impact_report` catches `RegistryUnavailable` around the default load only, sets `registry_entries=[]` and a new report field `registry_unavailable: str | None` (the reason). Injected `registry_entries=` -> `None`.
- `build_pr_impact_report` loads once, catches the same way, and passes both `registry_entries=[]` and the reason down (new keyword `registry_unavailable`), so each item's report carries it.
- `format_impact_report` and `format_pr_impact_report`: a line `Registry:             unavailable: <reason>` (PR format: `- **registry:** unavailable: <reason>`), the required-tests line says `(registry unavailable; naming-convention tests only)` when it has none, and `required_tests_registry_hit_count` prints `unavailable` instead of `0`. When available, output is byte-identical to today (no `registry` line added), so existing format tests stay green.
- `import yaml` stays in code_health_impact only if still used (the injected-path branch uses it).

## hybrid_retrieval recovery
`load_default_registry_index` was added in 62af1052a (parent 1a branch `agent-working-registry-cache-loader`, last at cec7cf7d9; not an ancestor of main). Main's file has since changed (PR-A #1168 flips `DOWNWEIGHT_WIDER_HISTORY`, #1163 added history down-weighting). Re-apply only the function (cec7cf7d9 l.104-123) beside `load_registry_index`, after merging origin/main once #1168 lands; do not copy the file. Its two tests (t12, f2) live in the 1a `tests/tools/test_registry_cache.py`, which main already has without them (grep: absent): append those two. Mutant M8 (key the lru cache by path only -> t12 red) comes from the 1a test_plan.

## Hash pins (AC5)
The three `test_no_code_changes_to_named_tools_modules` tests now pin only `tools/context_packet_assembler.py` (#1163 removed the `tools/hybrid_retrieval.py` entry with a comment in each file). This ticket edits hybrid_retrieval.py, not the assembler, so no pin changes and no owner ask is needed. If a reviewer finds a pin still naming hybrid_retrieval, stop and ask.

## Route / ownership
`tools/hybrid_retrieval.py` and `tools/registry_cache.py` are agent-working (SESSION-ROUTE ticket); `codebase/reports/*` is codebase-owned, owner-approved on #1093 7836579723 item 1. Design-fit: no trigger (no src change, no new durable record, no new shared mechanism; the loader exists).
