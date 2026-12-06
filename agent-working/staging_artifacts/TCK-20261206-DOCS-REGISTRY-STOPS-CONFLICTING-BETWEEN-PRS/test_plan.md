---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan: shared registry loader (Phase 1)

Written at plan stage; nothing run. File: `tests/tools/test_registry_cache.py` (new). Fixtures build a tmp git repo (`git init`, a few docs and tickets with frontmatter, `git add`) and point the loader at it with `root=`; the generator is the real `generate_registry`, wrapped by a call counter via monkeypatch so "no regeneration" is observable. No live repo state is read or written.

## New tests
- T1 missing: no cache directory; first `registry_entries(root)` regenerates once, returns the expected entries, and creates exactly `<fp>.yaml`.
- T2 stale: after T1, change a ticket title and `git add`; the fingerprint changes; the next read regenerates (counter 2) and serves the new title. Variant: add a new tracked doc; remove a tracked doc.
- T3 fresh: two reads with nothing changed; counter stays at 1; the second read does not rewrite the file (mtime equal).
- T4 failure: monkeypatch the generator to return exit 1 / raise; the call raises `RegistryUnavailable` with the exit code in the message; no `<fp>.yaml` and no `.tmp.` file is left; a pre-existing older cache file is untouched; the reader never receives `[]`.
- T5 uncommitted edit (planner point 1): a tracked, UNSTAGED edit to a ticket body (no `git add`): fingerprint differs from the committed state and the served entries show the edit. Control: the same edit leaves `git ls-files -s` output byte-identical, proving the test would pass vacuously on an index-only fingerprint (assert both facts so the test is not vacuous). Variants: unstaged deletion; untracked new ticket does NOT change the fingerprint and does not appear.
- T6 no `.git`: a plain directory and a `git archive`-shaped tree (extracted into a tmp dir under /mnt/data2 or tmp_path): `fingerprint()` is None; the read regenerates every process start, prints the one stderr line, writes no cache directory, and ignores a stale `docs/REGISTRY.yaml` placed in the tree (never trusted).
- T7 atomic write: simulate two concurrent regenerations (threads with a barrier inside the patched generator): both end with one complete `<fp>.yaml`; a reader started during the write never sees a partial file (reader opens only `<fp>.yaml`, never `.tmp.`); the final file parses as the full entry list.
- T8 worktree location: in a linked `git worktree add` fixture the cache directory is under that worktree's own git-dir, not the main one; `git status --porcelain` in the worktree stays empty after a read (the cache is invisible to git).
- T9 explicit path: `registry_entries(path=X)` reads X as is, never regenerates, even when X is stale (the test seam used by existing tests).
- T10 prune: after three different fingerprints, only the two newest `<fp>.yaml` remain; a foreign file in the directory is left alone.
- T11 lock-free reads: the fingerprint's git calls carry `--no-optional-locks` (assert on the recorded argv).
- T12 reader wiring, one per reader: `registry_query --layers x` with no `--registry` uses the loader; `premise_staleness_check.load_open_ticket_entries()` and `code_health_impact.load_registry_entries()` default to it and raise/handle `RegistryUnavailable` as designed (no silent `[]`); `hybrid_retrieval.load_default_registry_index()` rebuilds when the fingerprint changes; `pr_impact_report` passes no path.

## Mutants (each must turn the named test red; run in Implement on a scratch copy)
M1 fingerprint from `ls-files -s` only (drop the `-m` content hashes): T5 red. M2 drop the generator-code bytes from the fingerprint: a new test T2b (patch the generator module bytes) red. M3 include untracked files: T5 untracked variant red. M4 write the cache file in place instead of tmp+replace: T7 red. M5 swallow a generator failure and write `[]`: T4 red. M6 skip the `--no-optional-locks` flag: T11 red. M7 trust a tracked file when there is no `.git`: T6 red. M8 key the hybrid lru cache by path only: T12 red.

## Existing files to run in Implement (scoped, not the whole suite)
`tests/tools/test_generate_registry.py` (incl. `TestRealDocsTree`), `tests/integrity/test_registry_merge_driver.py`, `tests/tools/test_premise_staleness_check.py`, `tests/tools/test_hybrid_retrieval.py`, `tests/tools/test_context_packet_assembler.py`, `tests/codebase/test_code_health_impact.py`, `tests/codebase/test_pr_impact_report.py`, `tests/codebase/test_codebase_health_baseline.py`, `tests/tools/test_done_checker_static.py`, `tests/tools/test_record_hand_orchestrated_closure.py`, `tests/tools/test_post_commit_registry_regen.py`, `tests/tools/test_delivery_pre_push_advisory.py`, `tests/tools/test_docs_search.py`, `tests/static/test_ci_registry_resync_skip_jobs.py`, plus a registry_query test file if one exists (`git grep -l registry_query tests`). Host runs follow RPG-first and each needs rpg-planner's slot and the lead's S9.

## Evidence outside pytest
One measured regeneration on this host (cold, warm x2, `--check`, fingerprint alone) with `.out` paths. Pending the lead's S9 (rpg-planner's HOST GO is given, conditioned on it).

## Proof Plan
| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | review | table | git grep on 27ebb86b8 | every reader has a Phase 1 change or a reason for none | read plan.md section 5 against `git grep` |
| 2 | unit | tmp git repo, call counter, fault injection | generate_registry output | missing regenerates, stale regenerates, fresh does not, failure raises and never returns [] | pytest tests/tools/test_registry_cache.py -k "T1 or T2 or T3 or T4" |
| 2 (5th) | unit | index-vs-worktree control | git ls-files -s vs working bytes | an unstaged edit changes the fingerprint and the content | pytest tests/tools/test_registry_cache.py -k T5 |
| 2 | unit | race simulation | os.replace semantics | no torn or partial cache file | pytest tests/tools/test_registry_cache.py -k T7 |
| 3 | analysis | n/a in Phase 1 | Phase 2 ask | deferred | none |
| 4 | unit | existing | done_checker tests | a close with no generatable entry still fails | pytest tests/tools/test_done_checker_static.py -k registry |
