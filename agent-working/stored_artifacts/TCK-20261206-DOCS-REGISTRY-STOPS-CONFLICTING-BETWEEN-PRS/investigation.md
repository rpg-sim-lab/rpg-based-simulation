---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS
artifact_type: investigation
tags: [delivery, process-improvement]
---

# Investigation: shared registry loader (Phase 1, option B)

Written at plan stage (no code). Tree: origin/main 27ebb86b8, branch agent-working-registry-cache-loader. Method: `mcp__knowledge-search__search_docs` and `graphify query` first (both returned only the prior registry tickets and the generator; graphify's community result was dominated by unrelated `load_registry` names, so the reader list below comes from `git grep` on 27ebb86b8, not from the graph), then `git grep` and file reads.

## What the generator actually reads (this decides the fingerprint)
`tools/generate_registry.py::generate_registry(root, output, check=False, include=())`:
- Docs: `docs/**/*.md`, skipping the first path part in {archive, parity_ledger, scenarios, entity, brainstorm}.
- Tickets: `agent-working/tickets/done/*.md`, `done/*/*.md` (SEQUENCE.md excluded), `inprogress/*.md`, `todos/**/*.md` (SEQUENCE.md excluded).
- Per ticket, `agent-working/stored_artifacts/<ticket_id>/*.md` (the `artifact_files` list; existence only).
- Then `_drop_unindexable`: an entry survives only if its path is in `git ls-files` (tracked or staged) or named in `include`. When `root` is not a git top level (a `git archive` export, a plain directory), `indexable_paths` returns None and everything is indexed as-is.
- Content comes from the WORKING TREE file text, not the index blob. So the output depends on (a) the tracked/staged path set and (b) the working-tree content of those files. An unstaged edit changes the output; an untracked file does not.
- Code that shapes the output: `tools/generate_registry.py`, `tools/validate_frontmatter.py::extract_frontmatter`, `tools/agent_working_paths.py` (TICKETS, STORED_ARTIFACTS), and PyYAML's dump format.
- Output is byte-deterministic (TCK-20261015-REGISTRY-DETERMINISTIC-OUTPUT, no wall-clock line), so a cache regenerated in two places is identical.
- Exit codes: 0 ok, 1 doc frontmatter errors (the file is still written), 2 drift (`--check` only).
- Size on 27ebb86b8: docs/REGISTRY.yaml 2,858,559 bytes; 1,320 tracked docs; 10,615 tracked .md files under tickets and stored_artifacts.

## Why `git ls-files -s` alone is wrong (planner point 1)
`ls-files -s` lists the index blob id per path. A ticket edited but not staged keeps its index blob id, so the fingerprint would not change while the generator, which reads the working tree, would emit different content (a changed title, tags, or Related Code Areas). The fingerprint therefore needs: the tracked-or-staged path set (index), plus the working-tree content of every file under the roots whose working-tree bytes differ from the index (`git ls-files -m`, plus deleted-in-worktree `-d`). Untracked files stay out, because the generator drops them too. Edge: `skip-worktree`/`assume-unchanged` paths are invisible to `-m`; the repo uses neither (checked: `git ls-files -v | grep -c '^[hS]'` is 0 on this tree; re-check in Implement).

## Reader list, derived on 27ebb86b8 (not copied from Phase 0)
`git grep -n -E "REGISTRY\.yaml|_REGISTRY_PATH|load_registry_entries"` over tools, codebase, src, .claude/workflows, .github, Makefile, .gitattributes, registries, excluding tools/mechanism_registry (that is registries/mechanisms.yaml, a different file), then each hit read.

READERS of the file's contents (query-only):
1. `tools/registry_query.py` main(): `yaml.safe_load(Path(args.registry).read_text())`, default `docs/REGISTRY.yaml`, only for `--layers/--tags`.
2. `tools/hybrid_retrieval.py::load_registry_index` / `_load_registry_index_cached`: lru-cached by resolved path; no production caller on 27ebb86b8 (only `tests/tools/test_hybrid_retrieval.py:172` calls it; `tools/context_packet_assembler.py:32` imports the name but does not call it; `knowledge_search.py` passes `registry_index=None`, i.e. `{}`).
3. `tools/gate_checks/premise_staleness_check.py::load_open_ticket_entries`: `_REGISTRY_PATH` default; called at lines 114 and 142; returns `[]` when the file is missing (a silent-empty path: exactly the failure the loader must remove).
4. `codebase/reports/code_health_impact.py::load_registry_entries`: default `DEFAULT_REGISTRY_PATH`; also `build_impact_report` line 459; returns `[]` when missing.
5. `codebase/reports/pr_impact_report.py:55`: calls (4) with `repo_root / "docs" / "REGISTRY.yaml"`.

READS that must stay on the TRACKED file (they verify or measure the committed artifact):
6. `tools/gate_checks/done_checker_static.py::check_registry_entry_regenerated`: with `regenerate=False` it reads the on-disk file to see whether the committed file is stale ("registry_stale_on_disk"); with `regenerate=True` it writes it (with `include=` for the closing ticket). Its in-memory "fresh" generation (tmp dir) already exists.
7. `codebase/reports/codebase_health_baseline.py::measure_registry_size` (+ `codebase_health_snapshot.py:138` label): size and line count of the committed file as a repo metric.

WRITERS of the tracked file (explicit paths, unchanged in Phase 1):
8. `tools/generate_registry.py` CLI / `make docs-registry`.
9. `tools/agent-monitoring/record_hand_orchestrated_closure.py:863-870` (with `include=` for the closing ticket).
10. `tools/hooks/registry_post_merge_regen.sh` and the merge-commit branch of `tools/hooks/post-commit-reindex.sh` (`generate_registry.py --check`, then write and commit).
11. done_checker `--regenerate-registry` / the formal pipeline Finalize (`.claude/workflows/implement-ticket.js:2200` comment; calls the same function).

PATH-ONLY references (no read): `tools/delivery/pre_push_advisory_hook.py` check E (runs `--check`, 30 s default timeout, a source-root path list `_REGISTRY_SOURCE_ROOTS`); `.gitattributes:67` (`merge=registry-regen`); Makefile `docs-registry`, `docs-registry-check`, `setup-merge-drivers`; `tools/gate_checks/docs_search.py:56` (excludes it); `tools/agent_replay/defect_detectors.py:41` (exempt path); `tools/agent_codex_pilot_entrypoint/preparation.py:48` (lists it); `tools/test_architecture/registry_resync_skip.py:38` (CI skip gate); `registries/session_roles.yaml` (`may_write` lists); `codebase/reports/codebase_health_baseline.py:75` (pathspec exclusion). Not readers: `tools/open_ticket_overlap.py` imports parse helpers from generate_registry only; `tools/ticket_stats_report.py` says the registry is NOT its data source; the knowledge index (`tools/knowledge_search.py` and search tools) has no hit.

Difference from Phase 0's list: the two metric readers and done_checker are not "query" readers; routing them through a cache would change what they measure or verify (see plan §4).

TESTS naming the file or its readers (run in Implement): `tests/tools/test_generate_registry.py` (incl. `TestRealDocsTree` no-drift, CI), `tests/integrity/test_registry_merge_driver.py`, `tests/tools/test_premise_staleness_check.py`, `tests/tools/test_hybrid_retrieval.py`, `tests/codebase/test_code_health_impact.py`, `tests/codebase/test_pr_impact_report.py`, `tests/codebase/test_codebase_health_baseline.py`, `tests/tools/test_done_checker_static.py`, `tests/tools/test_record_hand_orchestrated_closure.py`, `tests/tools/test_post_commit_registry_regen.py`, `tests/tools/test_delivery_pre_push_advisory.py`, `tests/tools/test_docs_search.py`, `tests/static/test_ci_registry_resync_skip_jobs.py`, `tests/tools/test_context_packet_assembler.py`.

## Concurrency facts
Seats run in separate worktrees on the same machine; each worktree has its own working tree and its own `git rev-parse --git-dir` (`.git/worktrees/<name>/`). `git ls-files`/`git diff` refresh the index and can take `index.lock`; read-only invocations should use `git --no-optional-locks` so a reader never fights a seat's commit for the lock.

## Measurement (planner point 2)
MEASURED 16:02:05Z to 16:02:20Z (S9 #1045 7460363092): regen 3.86 s cold, 3.24 s, 3.21 s; `--check` 4.39 s; max RSS 69 MB (131 MB for `--check`); all rc 0; the 3 outputs are byte-identical (sha256 d6c79ca4bf99483d2f40…, 2,859,741 bytes, 4370 entries); `git status --porcelain` unchanged. Files under /mnt/data2/tmp-u24/registry_cache/. `fingerprint()` is timed in Implement, since it does not exist yet. Needs rpg-planner's HOST GO (given 12-06 with conditions) and the lead's S9 record, which is not recorded yet. The number and its .out paths are added to this file and to plan.md §2 when it runs. Until then the plan states no timing and the fallback decision does not depend on it.

## Prior art read
TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX (driver; rejected B for change size), TCK-20260925/1111 (driver is local-only), TCK-20261015 (determinism), TCK-20261024 (pre-push check E), TCK-20260709-REGISTRY-DRIFT-CHECK-GATE, TCK-20260709-REGISTRY-REGEN-ON-CLOSE, TCK-20261005-REGISTRY-REGEN-INDEXES-UNTRACKED-FILES (the `git ls-files` rule). delivery_process.md lines 110-121 describe the done_checker read-only/regenerate split and the `include` rule; lines 428 and 479-481 the merge-tree rule and check E.

## Traced fingerprint inputs and the AC4 premise (added after plan review)
- Import closure of the generator: generate_registry -> validate_frontmatter (-> tag_registry, layer_registry) and tools.agent_working_paths; all stdlib besides PyYAML. `extract_frontmatter` (validate_frontmatter.py l.77-117) uses only `_FM_PATTERN` and `_LIST_VALUE_PATTERN`; `generate_registry.py` has no hit for `tag_registry|layer_registry|_layer_values|registries/`. The `registries/*.jsonl` bytes therefore cannot change the output.
- `_build_ticket_entry` emits a ticket with missing or unparseable frontmatter using defaults (stderr warning), so "bad frontmatter" does not make a closing ticket's entry disappear; AC4's example does not match the generator. The close fails only when the ticket is not in `done/` or is not tracked/staged.
