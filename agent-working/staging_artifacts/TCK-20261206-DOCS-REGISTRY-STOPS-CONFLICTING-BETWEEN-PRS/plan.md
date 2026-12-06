---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: Phase 1, one shared registry loader (option B, file stays committed)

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
1. a format tag `"registry-cache-v1"`, `yaml.__version__`, and the bytes of `tools/generate_registry.py`, `tools/validate_frontmatter.py`, `tools/agent_working_paths.py` (the generator and everything that shapes its output);
2. `git --no-optional-locks ls-files -s -z` restricted to `docs/`, `agent-working/tickets/` and `agent-working/stored_artifacts/`, kept only for `*.md` paths and, under `docs/`, outside the generator's skip list (imported as `_SKIP_DOC_SUBDIRS`, so it cannot drift): the path and index blob id of every tracked-or-staged source file. This also covers added, removed and renamed files;
3. for every such path that `git ls-files -m -z` reports modified in the working tree: the sha256 of its WORKING-TREE bytes; and a `deleted` marker for each `git ls-files -d -z` path.
Untracked files are left out on purpose: `generate_registry` drops them too (`indexable_paths`), so including them would only cause needless regeneration. An unstaged edit changes (3), which is exactly the case `ls-files -s` alone misses. `--no-optional-locks` keeps a read-only reader from taking `index.lock` against a seat that is committing.

### Cache location and atomicity (point 3)
`<git-dir>/registry-cache/<fingerprint>.yaml`, where `<git-dir>` is `git rev-parse --git-dir` (a linked worktree's own `.git/worktrees/<name>/`; the main checkout's `.git/`). It is outside the working tree, so it needs no `.gitignore` edit (that edit would have been the only one), is per worktree, is removed with `git worktree remove`, and cannot show up in `git status`.
- The file NAME is the fingerprint. "Fresh" means "a file named for the current fingerprint exists". There is no sidecar. This is a deliberate change from "sidecar last": with a file plus a sidecar, two regenerations that overlap in time can leave a torn pair (B writes file, A writes file, A writes sidecar, B writes sidecar: the sidecar says B, the content is A's). With a content-addressed name a torn pair cannot exist.
- Write: generate to `<fp>.yaml.tmp.<pid>` in the same directory, then `os.replace` onto `<fp>.yaml`. Two readers regenerating at once both produce byte-identical output (the generator is deterministic), and the last replace wins harmlessly. A reader never opens a `.tmp.` file.
- Prune after a successful write: keep the two newest `<fp>.yaml` by mtime, delete the other files in that directory that this module created (names matching `^[0-9a-f]{64}\.yaml$`). Never touches anything else. This deletes only this module's own cache files, in the cache directory it created; flag in the S10 as a self-managed cache, not a data delete.
- Disk: about 2.9 MB per file, at most two per worktree.

### Failure (AC2 case 4)
Generator exit not 0 (1 = doc frontmatter errors, anything else) or any exception: raise `RegistryUnavailable`; write nothing; leave older cache files untouched; never return `[]`. An existing `<fp>.yaml` is only ever a complete, successfully generated file because of the tmp-then-replace rule.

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
One cold and two warm full regenerations plus one `--check`, timed on this host. Gate: rpg-planner HOST GO received (12-06, conditions: lead's S9 first, busy_gate v4, tmp output under /mnt/data2/tmp-u24 only, leave the tmp files). The S9 is not recorded yet, so the run has not happened. The number and its `.out` paths go here and in `investigation.md` when it runs; the plan's decisions do not depend on it. Also timed in the same run: `fingerprint()` alone (the cost of a fresh-cache read), which the plan needs to show a read is cheap when nothing changed.

## 3. Phase 1 file list
New: `tools/registry_cache.py`; `tests/tools/test_registry_cache.py`.
Edited (one hunk each): `tools/registry_query.py` (default `--registry` None, load through the loader); `tools/hybrid_retrieval.py` (a `load_default_registry_index()` beside the path-taking function, which stays); `tools/gate_checks/premise_staleness_check.py` (`load_open_ticket_entries` default); `codebase/reports/code_health_impact.py` (`load_registry_entries` default) and `codebase/reports/pr_impact_report.py` (line 55 passes no path).
Not edited, with the reason: see §5.

### OWNERSHIP FLAG for the planner (found with `route`, 27ebb86b8)
The ticket says Phase 1 is "agent-working-owned code, no owner ask". `python3 -m tools.sessions.route` says otherwise for part of it:
- `tools/registry_cache.py` (new), `tools/registry_query.py`, `tools/hybrid_retrieval.py`: `unowned` (no domain's owns glob matches).
- `codebase/reports/code_health_impact.py`, `codebase/reports/pr_impact_report.py`: owned by the `codebase` domain.
- `tools/gate_checks/premise_staleness_check.py`: agent-working (mine).
- tests: `tests/tools/*` split rpg + agent-working; `tests/codebase/*` split rpg + codebase.
Decision needed before Implement (not mine to make): (a) the planner asks the codebase seat to OK, or take, the two `codebase/reports` hunks, and the unowned `tools/*.py` files get an owner via the roster pass or the lead's ruling; or (b) Phase 1 splits: 1a is the loader, its tests and the agent-working reader (`premise_staleness_check`), and 1b is the other four readers by their owners. My recommendation is (a), since each reader hunk is a few lines and one PR is easier to review.

## 4. Revert path
Revert the Phase 1 PR: the new module and test file go, the five reader hunks return to opening the file. The tracked `docs/REGISTRY.yaml` is untouched by Phase 1, so no data moves. A leftover `<git-dir>/registry-cache/` is inert (outside the tree, untracked); deleting it is the owner's call, not needed.

## 5. Reader table (planner point 5; derived with `git grep` on 27ebb86b8)
| # | file | kind | Phase 1 change | why |
|---|---|---|---|---|
| 1 | tools/registry_query.py main() | query reader | default `--registry` becomes None; None goes through `registry_entries()`, an explicit path is read as today | `--layers/--tags` only ask questions |
| 2 | tools/hybrid_retrieval.py `load_registry_index` | query reader (no production caller) | keep the path-taking function (tests call it); add `load_default_registry_index()` that builds the same index from `registry_entries()`; lru-cache key becomes the fingerprint | the lru cache keyed by path would serve a stale index in a long process |
| 3 | tools/gate_checks/premise_staleness_check.py `load_open_ticket_entries` (callers l.114, l.142) | query reader | default path None uses the loader; injected `registry_path` unchanged | today it returns `[]` on a missing file, a silent empty list |
| 4 | codebase/reports/code_health_impact.py `load_registry_entries` (+ l.459) | query reader | default uses the loader; missing file no longer returns `[]` | same silent-empty path |
| 5 | codebase/reports/pr_impact_report.py l.55 | query reader | stop passing `repo_root / "docs" / "REGISTRY.yaml"`; pass nothing | goes through (4) |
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
| 1 plan lists every reader with its Phase 1 change | §5 |
| 2 four cases | `test_registry_cache.py`: T1 missing cache, T2 stale fingerprint (source change), T3 fresh (generator call counter stays 0), T4 generator failure (clear error, no cache file, `[]` never returned); plus the planner's 5th: T5 unstaged edit changes the fingerprint and the served content |
| 3 Phase 2 two PRs | out of scope here; Phase 2 owner ask |
| 4 done_checker still fails a close with no generatable entry | unchanged code; Implement confirms an existing `test_done_checker_static.py` test covers a bad-frontmatter close and adds one if not |

## 7. CLAUDE.md and delivery_process.md
No wording change is needed for Phase 1. CLAUDE.md "After Work" (stage `docs/REGISTRY.yaml`, the driver paragraph) and the Graphify line "Query it with grep or python" stay true because the file stays committed and `make docs-registry` still writes it. delivery_process.md lines 110-121 (done_checker split, `include` rule) and 428/479-481 stay true because rows 6, 9 and 11 do not change. The loader's contract lives in its module docstring. If you want a "reading the registry from code" paragraph in delivery_process.md, that is a wording change and its own owner ask through the lead; I recommend deferring it to Phase 2 when the wording changes anyway.

## 8. Simpler-fix check (reasoned from the generator, not executed)
- Do nothing, re-sync each PR: today's cost, about 4 extra rounds per merge in a queue.
- A (main regenerates): blocked by ruleset 14220945 unless the owner adds a bypass actor (ticket Assumptions).
- Reorder entries so inserts spread (for example hash-ordered): small change (the sort in `sort_entries`), but it does not remove the rounds. Two PRs that each add an entry no longer overlap textually, yet each PR's committed file lacks the other's entry, so after the first merge the second PR's registry is stale and the CI drift test (`TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`) and the registry re-sync gate fail on its merge ref. The re-sync round stays. It also adds a one-time reorder diff that conflicts every open PR once, and makes the file unreadable by date. Cost: small code, large disruption, no gain.
- Phase 1 alone does not reduce conflicts (the file stays tracked); it is the safe seam that makes Phase 2's untracking a no-behaviour-change step. State it plainly in the PR so nobody expects fewer conflicts from Phase 1.
- Cheaper than B and still ending the conflicts: none found.

## 9. Cost and risk
Code: about 150 lines of module, about 60 changed lines across five readers, about 250 lines of tests. Risks: (1) fingerprint over-invalidates (extra regeneration, harmless) or under-invalidates (served stale: the 5th test and a mutant for each input class guard this); (2) a reader that today tolerates a missing file now sees `RegistryUnavailable`; readers 3-5 are advisory and catch it at their `main` to print an explicit "registry unavailable: <reason>" and carry on, never an empty registry that looks valid; (3) cold-start time on a fresh worktree (measure pending).

## 10. What I need from the planner before Implement
1. Ownership route for the unowned `tools/*.py` and the two `codebase/reports` hunks (§3 flag).
2. The lead's S9 for the timing run (rpg-planner's GO is conditioned on it).
3. OK or objection on two deviations: content-addressed cache with no sidecar (§1), and the cache living in `<git-dir>` instead of a gitignored path.
