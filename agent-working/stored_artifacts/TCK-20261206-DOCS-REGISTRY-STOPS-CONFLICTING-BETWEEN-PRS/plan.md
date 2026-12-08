---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: Phase 1a, one shared registry loader (option B, file stays committed)

Scope per the lead's D1 ruling (#1045 7460363092): Phase 1 is split. **1a (this plan, now):** the loader, its tests, `premise_staleness_check`, `tools/registry_query.py`, `tools/hybrid_retrieval.py`. **1b (waits for codebase-planner's OK):** the two `codebase/reports` readers (`code_health_impact`, `pr_impact_report`). Phase 2's owner ask waits for 1b as well, because every reader must go through the loader first.

Plan stage only. No code, no pytest, no long runs. Owner R1 #1045 7451903965; option B picked #1045 7452132670; dispatch from agent-working-planner-u24 (lead OK). Base origin/main 27ebb86b8. Facts behind every line are in `investigation.md`.

## 1. Design (answers planner points 1, 3, 4)

New module `tools/registry_cache.py` (stdlib + PyYAML only; imports `generate_registry`).

API:
- `registry_entries(root=None, path=None) -> list[dict]`: the entries. `path` given (tests, `--registry X`): plain read of that file, today's behaviour, no regeneration. `path` None: the managed cache.
- `ensure_registry(root=None) -> Path`: path of a fresh cache copy, regenerating when needed.
- `fingerprint(root) -> str | None`: None when `root` is not a git top level.
- `RegistryUnavailable(RuntimeError)`: raised on any generation failure; message carries the generator exit code and the last stderr lines.

### Fingerprint (point 1: uncommitted edits)
sha256 over, in this order:
1. a format tag `"registry-cache-v1"`, `yaml.__version__`, and the bytes of the generator's whole import closure, traced from the file (review R3):
   - `tools/generate_registry.py` (imports: argparse, re, sys, pathlib, yaml, `validate_frontmatter.extract_frontmatter` at l.34, `tools.agent_working_paths` at l.38; `subprocess` inside `indexable_paths`);
   - `tools/validate_frontmatter.py` (it imports `tag_registry` and `layer_registry` at l.30-38);
   - `tools/agent_working_paths.py` (imports only `pathlib`);
   - `tools/tag_registry.py` and `tools/layer_registry.py` (stdlib only).
   The `registries/*.jsonl` BYTES are deliberately NOT in the fingerprint. Shown with the lines: `extract_frontmatter` is `tools/validate_frontmatter.py` l.77-117 and uses only `_FM_PATTERN` and `_LIST_VALUE_PATTERN` plus string operations, with no call into `tag_registry`/`layer_registry` (the imports at l.30-38 feed the validator functions further down the file, not this one), and `grep -n -E "tag_registry|layer_registry|_layer_values|registries/" tools/generate_registry.py` returns nothing. So no registry data can reach the generated entries. The two `.py` registry modules ARE hashed anyway, as a guard: if a later edit makes `extract_frontmatter` consult them, the fingerprint already moves with their code, and a test (T14) pins the premise by asserting the generated output is byte-identical after a `registries/tag_registry.jsonl` edit.
2. `git --no-optional-locks ls-files -s -z` restricted to `docs/`, `agent-working/tickets/` and `agent-working/stored_artifacts/`, kept only for `*.md` paths and, under `docs/`, outside the generator's skip list (imported as `_SKIP_DOC_SUBDIRS`, so it cannot drift): the path and index blob id of every tracked-or-staged source file. This also covers added, removed and renamed files;
3. for every such path that `git ls-files -m -z` reports modified in the working tree: the sha256 of its WORKING-TREE bytes; and a `deleted` marker for each `git ls-files -d -z` path.
Untracked files are left out on purpose: `generate_registry` drops them too (`indexable_paths`), so including them would only cause needless regeneration. An unstaged edit changes (3), which is exactly the case `ls-files -s` alone misses. `--no-optional-locks` keeps a read-only reader from taking `index.lock` against a seat that is committing.

### Cache location and atomicity (point 3)
`<git-dir>/registry-cache/<fingerprint>.yaml`, where `<git-dir>` is `git rev-parse --git-dir` (a linked worktree's own `.git/worktrees/<name>/`; the main checkout's `.git/`). It is outside the working tree, so it needs no `.gitignore` edit (that edit would have been the only one), is per worktree, is removed with `git worktree remove`, and cannot show up in `git status`.
- The file NAME is the fingerprint. "Fresh" means "a file named for the current fingerprint exists". There is no sidecar. This is a deliberate change from "sidecar last": with a file plus a sidecar, two regenerations that overlap in time can leave a torn pair (B writes file, A writes file, A writes sidecar, B writes sidecar: the sidecar says B, the content is A's). With a content-addressed name a torn pair cannot exist.
- Write: generate to `<fp>.yaml.tmp.<pid>` in the same directory, then `os.replace` onto `<fp>.yaml`. Two readers regenerating at once both produce byte-identical output (the generator is deterministic), and the last replace wins harmlessly. A reader never opens a `.tmp.` file.
- Bound and prune (R7, lead's D1): **N = 2**. After a successful write, keep the file for the current fingerprint plus the one newest other by mtime (so N=2 counts the current one), and unlink the rest of this module's own files in that directory (names matching `^[0-9a-f]{64}\.yaml$`; `.tmp.<pid>` files older than 10 minutes with this pattern are removed too, so a crashed writer cannot leak). It never touches any other file and never the current fingerprint's file. It deletes only this module's own cache files in the cache directory it created: the S10 calls it a self-managed cache, not a data delete.
- Prune while another process is reading: (a) POSIX `unlink` leaves an already-open file readable to its holder; a reader reads it in one `read_text` right after opening, so a delete mid-read changes nothing. (b) A reader that resolved `<fp>.yaml` but had not opened it yet can hit `FileNotFoundError`. That is treated as a cache MISS, never as an error or an empty registry: the reader recomputes the fingerprint once and regenerates (or reads the file now present), at most one retry; a second `FileNotFoundError` raises `RegistryUnavailable` with the path. (c) The file for the pruning process's own current fingerprint is never pruned, so the common case (everyone on the same tree) cannot lose its file.
- Disk: about 2.9 MB per file, at most N = 2 per worktree (about 6 MB).

### Failure (AC2 case 4)
Generator exit not 0 (1 = doc frontmatter errors, anything else) or any exception: raise `RegistryUnavailable`; write nothing; leave older cache files untouched; never return `[]`. An existing `<fp>.yaml` is only ever a complete, successfully generated file because of the tmp-then-replace rule.

### Reader behaviour on failure (review R2)
`RegistryUnavailable` must never look like a pass.
- `premise_staleness_check`: on `RegistryUnavailable` it prints `registry unavailable: <reason>` and reports NOT RUN, with a result and exit code that differ from a clean pass (the exact exit value is chosen in Implement from the module's existing codes and written into its docstring; a clean pass and a NOT RUN are never the same value). Library function `load_open_ticket_entries` raises; its two callers (l.114, l.142) are the places that turn it into NOT RUN.
- `code_health_impact` / `pr_impact_report` / `registry_query`: the report marks its registry section `unavailable: <reason>` (no related-tests or docs from the registry, never a section that looks populated and empty); `registry_query` exits 1 with the message (it already exits 1 on a missing file).
- `hybrid_retrieval.load_default_registry_index`: raises; no production caller exists today.

### No `.git` (point 2)
`fingerprint()` is None when `git rev-parse --show-toplevel` fails or differs from `root` (a `git archive` export, a tarball, an rpg-measure scratch tree). Then: regenerate into a temp file on every process's first call, parse, delete the temp file, memoize in-process, print one line to stderr (`registry_cache: <root> is not a git checkout; regenerating, no cache`). The tracked `docs/REGISTRY.yaml` in such a tree is never trusted: it cannot be proven fresh. Behaviour matches `generate_registry` itself, which indexes everything when it is not in a git checkout. Cost: one regeneration per process; measured number pending (§2).

### Who may write the tracked file (point 4)
Decision: AGREE with the lean. Query-only readers never write `docs/REGISTRY.yaml`; they read the cache copy. Only the explicit writers (`make docs-registry`, `generate_registry.py`, the closure tool, done_checker `--regenerate-registry`/Finalize, the post-merge and post-commit hooks) write it, as today.
Reasons:
- A reader that rewrites the tracked file dirties the worktree under commands that are read-only by contract (gate checks, impact reports, `registry_query`). That puts a stray `docs/REGISTRY.yaml` diff into whatever the seat commits next, which is the churn this ticket exists to remove.
- delivery_process.md (lines 110-113) states the done_checker CLI "never writes a tracked file" and "reports a stale file rather than rewriting it". A reader that wrote would contradict it.
- A writing reader races with a seat's own commit.
Against it, considered: the cache copy can differ from the tracked file between a source change and the next `make docs-registry`. That is acceptable: the cache is the more correct of the two, and the committed file stays what CI and done_checker verify (§5 rows 6-7).

## 2. Measurement (point 2)
The S9 run is regen only (review R4): `/usr/bin/time -v <venv>/bin/python tools/generate_registry.py --root <my worktree> --output /mnt/data2/tmp-u24/registry_cache/regen_<n>.yaml` three times, then once with `--check`, `.out` files in `/mnt/data2/tmp-u24/registry_cache/`. Never the default `--output` (it would rewrite the tracked file). Gate: rpg-planner HOST GO (12-06; busy_gate v4 first, rc 9 means stop; leave the tmp files) and the lead's S9, which I read before starting. RUN 16:02:05Z to 16:02:20Z (S9 #1045 7460363092, rpg-planner's HOST GO, busy_gate v4 rc 0, no pytest; generator blob 5194e247f, HEAD 693251b7b):
| run | wall | max RSS | rc |
|---|---|---|---|
| regen 1 (cold) | 3.86 s | 68,676 kB | 0 |
| regen 2 | 3.24 s | 69,104 kB | 0 |
| regen 3 | 3.21 s | 69,080 kB | 0 |
| `--check` | 4.39 s | 131,636 kB | 0 (In sync: 4370 entries) |
The three regenerations are byte-identical (sha256 d6c79ca4bf99483d2f40…, 2,859,741 bytes). `git status --porcelain` is identical before and after. `.out` files: `/mnt/data2/tmp-u24/registry_cache/{timing_1,timing_2,timing_3,timing_4_check,gate}.out`, the three `regen_<n>.yaml` (left for an owner delete through the planner), `status_before.txt`, `status_after.txt`.
What it means: a cache miss costs one regeneration of about 3.3 to 3.9 s; a no-`.git` tree pays that once per process; a fresh-cache hit costs the fingerprint only (to be measured in Implement).
`fingerprint()` does not exist yet, so its cost is timed in Implement (review R4), not in the S9 run: once cold and once per call on a warm tree. The per-call cost of `hybrid_retrieval.load_default_registry_index()` (it fingerprints on every call, since a long process must notice a change) is reported in the Test Summary (review R5).

## 3. Phase 1 file list
New: `tools/registry_cache.py`; `tests/tools/test_registry_cache.py`.
Edited in 1a (one hunk each): `tools/registry_query.py` (default `--registry` None, load through the loader); `tools/hybrid_retrieval.py` (a `load_default_registry_index()` beside the path-taking function, which stays); `tools/gate_checks/premise_staleness_check.py` (`load_open_ticket_entries` default).
Deferred to 1b (codebase-planner's OK first): `codebase/reports/code_health_impact.py` (`load_registry_entries` default) and `codebase/reports/pr_impact_report.py` (line 55 passes no path). Phase 1a leaves them reading the tracked file exactly as today; the loader's API already supports them, so 1b is two small hunks plus their tests.
Not edited, with the reason: see §5.

### Ownership (resolved by the lead, #1045 7460363092, D1)
`tools/registry_cache.py` (new), `tools/registry_query.py` and `tools/hybrid_retrieval.py` were unowned by `route` on 27ebb86b8; the lead ruled they are registry and search process tooling and agent-working takes them under the `tools/**` route. Making that durable in the route config is a separate follow-up of the planner's, not this PR. `codebase/reports/*` stay codebase-owned and form Phase 1b. Tests under `tests/tools/*` are split rpg + agent-working, as `route` reports.

## 4. Revert path
Revert the Phase 1 PR: the new module and test file go, the three 1a reader hunks (premise_staleness_check, registry_query, hybrid_retrieval) return to opening the file. The tracked `docs/REGISTRY.yaml` is untouched by Phase 1, so no data moves. A leftover `<git-dir>/registry-cache/` is inert (outside the tree, untracked); deleting it is the owner's call, not needed.

## 5. Reader table (planner point 5; derived with `git grep` on 27ebb86b8)
| # | file | kind | Phase 1 change | why |
|---|---|---|---|---|
| 1 | tools/registry_query.py main() | query reader | default `--registry` becomes None; None goes through `registry_entries()`, an explicit path is read as today | `--layers/--tags` only ask questions |
| 2 | tools/hybrid_retrieval.py `load_registry_index` | query reader (no production caller) | keep the path-taking function (tests call it); add `load_default_registry_index()` that builds the same index from `registry_entries()`; lru-cache key becomes the fingerprint | the lru cache keyed by path would serve a stale index in a long process |
| 3 | tools/gate_checks/premise_staleness_check.py `load_open_ticket_entries` (callers l.114, l.142) | query reader | default path None uses the loader; injected `registry_path` unchanged; on `RegistryUnavailable` the callers print `registry unavailable: <reason>` and report NOT RUN (review R2) | today it returns `[]` on a missing file, a silent empty list |
| 4 | codebase/reports/code_health_impact.py `load_registry_entries` (+ l.459) | query reader, **1b** | default uses the loader; missing file no longer returns `[]`; the report marks its registry section unavailable | same silent-empty path; waits for codebase-planner |
| 5 | codebase/reports/pr_impact_report.py l.55 | query reader, **1b** | stop passing `repo_root / "docs" / "REGISTRY.yaml"`; pass nothing | goes through (4) |
| 6 | tools/gate_checks/done_checker_static.py `check_registry_entry_regenerated` | verifier of the COMMITTED file (+ writer with `regenerate=True`) | none | its read-only branch checks whether the file about to be committed is stale; a cache would hide exactly that. It already does a tmp in-memory fresh generation. Phase 2 item |
| 7 | codebase/reports/codebase_health_baseline.py `measure_registry_size`, snapshot label | metric of the committed file | none | measures the committed artifact; Phase 2 retires it (ticket Scope) |
| 8 | tools/agent-monitoring/record_hand_orchestrated_closure.py l.863 | writer | none | explicit writer with `include=` for the closing ticket |
| 9 | tools/hooks/registry_post_merge_regen.sh, post-commit-reindex.sh | writers | none | write and commit the tracked file by design |
| 10 | tools/generate_registry.py CLI, Makefile `docs-registry`, `docs-registry-check` | writers/checker | none | explicit |
| 11 | tools/delivery/pre_push_advisory_hook.py check E | `--check` runner | none | checks the committed file |
| 12 | path-only: .gitattributes, `setup-merge-drivers`, docs_search EXCLUDED_FILES, defect_detectors exempt path, agent_codex_pilot_entrypoint list, registry_resync_skip, session_roles `may_write` | no read | none | name the path only |
Tests naming the file: see `investigation.md`; they run in Implement as the Phase 1 test scope.

## 6. Acceptance criteria map
| AC | covered by |
|---|---|
| 1 plan lists every reader with its Phase 1 change | §5 (rows 4-5 are 1b; AC2 for those two closes with 1b) |
| 2 four cases | `test_registry_cache.py`: T1 missing cache, T2 stale fingerprint (source change), T3 fresh (generator call counter stays 0), T4 generator failure (clear error, no cache file, `[]` never returned); plus the planner's 5th: T5 unstaged edit changes the fingerprint and the served content |
| 3 Phase 2 two PRs | out of scope here; Phase 2 owner ask |
| 4 done_checker still fails a close with no generatable entry | unchanged code. Existing tests in `tests/tools/test_done_checker_static.py`: `test_check_registry_entry_regenerated_fails_when_entry_absent`, `test_registry_entry_check_ordering_guard_fails_if_ticket_still_inprogress`, `test_run_finalize_selfcheck_surfaces_missing_registry_entry` (FAIL), plus `..._nonzero_tool_exit_does_not_fail` and `..._passes_when_entry_present` (PASS). Finding: AC4's example "bad frontmatter" does not produce a missing entry: `_build_ticket_entry` emits a ticket with unparseable or missing frontmatter using defaults (warning to stderr), so its entry exists. The cases that DO leave no entry are a ticket not in `done/` or not tracked/staged (`ticket_not_staged`). Suggest rewording AC4's example to those; the three FAIL tests above are the proof, no new test needed |

## 7. CLAUDE.md and delivery_process.md
No wording change is needed for Phase 1. CLAUDE.md "After Work" (stage `docs/REGISTRY.yaml`, the driver paragraph) and the Graphify line "Query it with grep or python" stay true because the file stays committed and `make docs-registry` still writes it. delivery_process.md lines 110-121 (done_checker split, `include` rule) and 428/479-481 stay true because rows 6, 9 and 11 do not change. The loader's contract lives in its module docstring. If you want a "reading the registry from code" paragraph in delivery_process.md, that is a wording change and its own owner ask through the lead; I recommend deferring it to Phase 2 when the wording changes anyway.

## 8. Simpler-fix check (reasoned from the generator, not executed)
- Do nothing, re-sync each PR: today's cost, about 4 extra rounds per merge in a queue.
- A (main regenerates): blocked by ruleset 14220945 unless the owner adds a bypass actor (ticket Assumptions).
- Reorder entries so inserts spread (for example hash-ordered): small change (the sort in `sort_entries`), but it does not remove the rounds. Two PRs that each add an entry no longer overlap textually, yet each PR's committed file lacks the other's entry, so after the first merge the second PR's registry is stale and the CI drift test (`TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`) and the registry re-sync gate fail on its merge ref. The re-sync round stays. It also adds a one-time reorder diff that conflicts every open PR once, and makes the file unreadable by date. Cost: small code, large disruption, no gain.
- Phase 1 alone does not reduce conflicts (the file stays tracked); it is the safe seam that makes Phase 2's untracking a no-behaviour-change step. State it plainly in the PR so nobody expects fewer conflicts from Phase 1.
- Cheaper than B and still ending the conflicts: none found.

## 8b. PR Known gap (review R6)
The Phase 1 PR body carries this line under Known gaps: "Phase 1 alone does not reduce conflicts: the file stays tracked and every PR still carries it. Phase 1 is the seam that makes Phase 2's untracking a no-behaviour-change step." The ticket's Completion Summary gets the same `Known gap:` line, so `pr_render` picks it up.

## 9. Cost and risk
Code: about 150 lines of module, about 60 changed lines across five readers, about 250 lines of tests. Risks: (1) fingerprint over-invalidates (extra regeneration, harmless) or under-invalidates (served stale: the 5th test and a mutant for each input class guard this); (2) a reader that today tolerates a missing file now sees `RegistryUnavailable`; readers 3-5 are advisory, so they report `registry unavailable: <reason>` / NOT RUN (see "Reader behaviour on failure"), never an empty registry or a result that reads as a pass; (3) cold-start time on a fresh worktree (measure pending).

## 10. Open items before Implement
1. Planner review of this revision (R2-R7, 1a scope), then the lead's OK.
2. codebase-planner's OK for 1b: not needed for 1a; Phase 2's owner ask waits for it.
3. The two deviations (content-addressed cache without a sidecar; cache in `<git-dir>`) were accepted in review R1.

## Note added after CI (moved to 1b)
The `hybrid_retrieval.py` hunk in sections 3 and 5 (row 2), the hybrid tests (T12 hybrid, F2 hybrid) and mutant M8 were dropped from this PR after #1079 went red at 37dcf64a4: three 2026-08-02 decision tests pin the sha256 of `tools/hybrid_retrieval.py`, and a pin change is an owner ask. Lead's option A (#1045 7461446384). They move to TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS. The text above is left as it was written.
