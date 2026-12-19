---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: untrack docs/REGISTRY.yaml (Phase 2)

Written at plan stage. Standard tier, route R1, evidence tier SMALL. No src change, no new durable record, no new shared mechanism: no design-fit trigger. Lead ruling Q1: untrack plus `.gitignore`, the loader regenerates on demand on every checkout, no bot or CI commits to main. Code waits for #1169 (Phase 1b) to merge, then a new branch off main; the owner ask below must be answered yes first. This plan branch is `agent-working-registry-untrack`.

## Ordered steps (each file class comes from investigation.md; KEEP means no edit)
P1. `git rm --cached docs/REGISTRY.yaml`; add `docs/REGISTRY.yaml` to `.gitignore`. Same commit as everything below so no commit is half-way.
P2. done_checker_static.py (`check_registry_entry_regenerated`, l.1537-1640): always generate to a temp path with `include=[closing ticket, its stored artifacts]` and read that; never read `docs/REGISTRY.yaml`; drop `registry_file_missing` and the "stale file, run make docs-registry, then stage it" FAIL; keep the "ticket not tracked/staged" guard (AC3). `--regenerate-registry` becomes an accepted no-op flag (callers keep working) with a deprecation line in `--help`. Permanent test: an on-disk stale `docs/REGISTRY.yaml` that lacks the ticket must not change the verdict (planner R2, was by-hand mutant M-1).
P3. record_hand_orchestrated_closure.py l.886-894: remove the regeneration call (the ignored local copy is not needed at close). Docstring l.82-84 wording.
P4. Retire the merge driver and the regen hooks: delete `tools/hooks/registry_post_merge_regen.sh`; remove the registry block (l.33-42) from `tools/hooks/post-commit-reindex.sh` (reindex part stays); Makefile: remove `setup-merge-drivers` and `docs-registry-check` (and from `.PHONY`/help), keep `docs-registry`, reword the `install-hooks` help; remove the `.gitattributes` block l.38-67 (the `merge=union` lines stay).
P5. pre_push_advisory_hook.py: retire check E (l.47-51, 213, 217-236) and the l.320 refresh-warning text about the registry.
P6. route_scope.py l.61: drop `python3 tools/generate_registry.py --check` from `GENERATOR_CHECKS`; `generate_registry.py --check` itself stays (a CLI option, no caller).
P7. codebase/reports/codebase_health_baseline.py `measure_registry_size()`: measure the loader's cache copy (`ensure_registry()`); on `RegistryUnavailable` report "not measured", never `(0, 0)`. Snapshot label unchanged. Needs the owner OK in the ask below (codebase-owned; 1b's OK named only the two report files).
P8. Tests: delete `tests/integrity/test_registry_merge_driver.py` and `tests/tools/test_post_commit_registry_regen.py`; in `test_generate_registry.py` drop `TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry` and keep `test_registry_exits_zero_on_real_docs_tree`; remove check E cases from `test_delivery_pre_push_advisory.py` and the registry cases from `test_post_commit_reindex_opt_in.py`; update `test_done_checker_static.py`, `test_close_sequence_repairs.py`, `test_post_close_check.py`, `test_record_hand_orchestrated_closure.py`, `test_closure_recorder_folded_phases.py` for P2/P3; `test_route_scope.py` for P6; `tests/codebase/test_codebase_health_baseline.py` for P7. Add: done_checker closes a ticket on a tree with no `docs/REGISTRY.yaml`; a fresh-checkout run of `registry_query` with no file.
P9. tools/delivery/resync_main.sh (required, planner R1: once the file is ignored its `git add docs/REGISTRY.yaml` fails, git refuses ignored paths without -f; tools/delivery is the planner's domain, so not in the owner ask): remove the registry steps (l.77-80 abort staging, l.87-95 regenerate/add/--check) and the empty-driver `-c`; any merge conflict aborts. `tests/tools/test_delivery_resync_main.py` follows. `merge_ready.py` and `verify_record.py` change comments only if at all; the driver flag stays for branches cut before the landing.
P10. Wording (exact text for the owner-owned files is in "Owner ask"): CLAUDE.md l.97 and l.372; delivery_process.md l.175-186, l.498, l.562-564; docs/README.md l.107-127; README.md l.90, l.95; docs/ai/{README,agents,system_overview,workflows,ticket-lifecycle,agent_infrastructure_audit}.md; docs/guidelines/agent_working_environment.md l.236; .claude/agents/{concern-investigator,investigator,architecture-reviewer,mechanics-auditor,security-reviewer}.md (the "if the file does not exist" fallbacks would fire on every fresh checkout: point them at `python3 tools/registry_query.py`); `.claude/skills/create-tickets/SKILL.md` and `.agents/skills/create-tickets/SKILL.md`; comments in implement-ticket.js l.2199-2202 and create-tickets.js l.408; docs/parity_ledger/infrastructure.yaml (check the "committed/tracked" lines). `tests/tools/test_concern_investigator_agent_definition.py` follows the prompt edit.
Ownership (planner fyi): README.md and the Makefile are the lead's (it reviews the PR); docs/parity_ledger/infrastructure.yaml is rpg-planner's, so its edit is limited to the "committed/tracked" wording.
P11. Order of checks before closing: `git grep -l` each changed module name under tests/ and run every file listed; `generate_registry.py --check` is no longer a close gate; knowledge index update (docs changed).

## Untouched (checked)
`tools/test_architecture/registry_resync_skip.py`, the `resync-gate` job and `tests/static/test_ci_registry_resync_skip_jobs.py`, `tests/unit/tools/test_registry_resync_skip.py`: nothing in P1-P10 edits them (the exclude pathspec matches nothing once the file is untracked). `docs/engine/contracts/*`, `registries/*`, `tools/docs_search` exclusion, `agent_replay` exemption: KEEP.

## What happens to an open PR that still carries the file
The landing needs an empty PR queue; the lead picks the moment. A PR opened before the landing that still has `docs/REGISTRY.yaml` in its diff gets a one-time modify/delete conflict on the first merge of main. Its owner resolves it with: `git merge origin/main`, then `git rm --cached docs/REGISTRY.yaml` (the generated file is dropped; nothing of it is worth keeping), then `git commit --no-edit` and push. If the branch only changed the registry the PR then has nothing of its own for that file and closes normally. After the merge the local working copy disappears (git removes the deleted path): run `make docs-registry` once to get a grep-able local copy. `resync_main.sh` after P9 aborts with that conflict named, and this recipe goes in its message.
PR body cleanup note, one cleanup per CLONE (hooks and `.git/config` live in the common dir shared by all worktrees of a clone; clones: u24 main clone, ubuntu clone). Per clone: (1) at the pre-landing sha, `cmp "$(git rev-parse --git-common-dir)/hooks/post-merge" tools/hooks/registry_post_merge_regen.sh`; only if identical, `rm` it (a differing file is someone's own hook: leave it); (2) `git config --unset merge.registry-regen.driver` and `git config --unset merge.registry-regen.name`; (3) `make install-hooks` to refresh the post-commit copy (it then has no registry block). Removing the hook file is the clone owner's action, not mine for another clone. On the u24 clone today both installed copies are byte-identical to the repo sources (checked with cmp).

## Owner ask (the ONE ask; paste-ready; no edit until the owner says yes)
All BEFORE text below is quoted verbatim from origin/main `9d98f8e42` (the sha this plan branch was cut from); re-quote at the pre-landing sha if main moves. Asks the owner to approve: (a) the CLAUDE.md wording; (b) the delivery_process.md and docs/README.md wording; (c) dropping `TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry` (CI test); (d) the codebase-owned `codebase_health_baseline.py::measure_registry_size` change (P7: "not measured", never `(0, 0)`). The resync_main.sh change (P9) is tools/delivery, the planner's domain, and is not part of the ask.

**KEEP OFF list:** cleared. The lead ruled on 12-18 that owner-approved text overrides a seat's keep-off list (precedent #1168 under 7836579723); the lead sends ubuntu an fyi on #634 with the approved diff.

**Landing effect (the cost the owner accepts):** until each clone runs the 3-step cleanup (plan.md, "PR body cleanup note"), the stale `post-merge` and `post-commit` hook copies fail loudly on every merge (they exit non-zero under `set -e` at `git add docs/REGISTRY.yaml` on the now-ignored path); the merge itself is unaffected and nothing is committed. Each clone's seat runs the cleanup at landing: the u24 main clone and the ubuntu clone.

### Every REGISTRY hit in CLAUDE.md at `9d98f8e42` (`git grep -n -i registry CLAUDE.md`)
| line | text (start) | class |
|---|---|---|
| 97 | "`docs/REGISTRY.yaml` is regenerated unconditionally as part of Finalize's ..." | EDIT |
| 107 | "**Also run the mechanism-registry changed-code advisory** ..." (mechanism registry, not docs/REGISTRY.yaml) | KEEP |
| 191 | "`layer` is a hard allowlist ... `registries/layer_registry.jsonl`" | KEEP |
| 193 | "Tags are a hard allowlist ... `registries/tag_registry.jsonl`" | KEEP |
| 226 | "...a stable location in entity/world/registry state ..." | KEEP |
| 359 | "...(doc wording, monitoring week close-outs ..., glossary, registry or summary text) ride in the next PR ..." | KEEP (generic "registry text" ride-along, not the file) |
| 372 | "`docs/REGISTRY.yaml` is the authoritative flat index ..." | EDIT |

### CLAUDE.md, After Work, line 97
BEFORE (verbatim, whole bullet):
```
- `docs/REGISTRY.yaml` is regenerated unconditionally as part of Finalize's post-migration self-check (all tiers, including hotfix) — no manual `make docs-registry` step is needed. Always stage the regenerated file (`git add docs/REGISTRY.yaml`) as part of ticket close, alongside `agent-working/agent-monitoring/`. Run `make setup-merge-drivers` once (repo-wide, not per-worktree — see `TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX`) so a `docs/REGISTRY.yaml` merge conflict between two concurrently-closed tickets regenerates automatically instead of needing the manual "take either side + rerun `make docs-registry`" resolution — that manual path still works and is still the fallback if the driver isn't installed. **This driver regenerates only after a local `git merge` run through your own worktree: the post-merge hook, or, for a merge that stopped on another conflict and is finished with `git commit`, the post-commit hook (installed by `make install-hooks`; rerun it once per clone to pick up hook changes). Rebase and cherry-pick keep one side and never regenerate; only the CI no-drift test (`tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`) catches that, so run `make docs-registry` after either. The driver also has no effect on GitHub's own server-side PR merge-ref computation** (`refs/pull/N/merge`), which never sees your local `.git/config` driver registration. A `docs/REGISTRY.yaml`-only PR going `CONFLICTING` is expected and normal in that case, not a sign the driver failed — fetch and merge `origin/main` locally (where the driver *does* apply) and push, same as any other conflict.
```
AFTER (whole bullet):
```
- `docs/REGISTRY.yaml` is a generated local copy, not a tracked file (it is in `.gitignore`). Nothing stages it at ticket close and no merge driver or hook regenerates it. Readers go through `tools/registry_cache.py`, which rebuilds a per-worktree cache on demand; `make docs-registry` writes the local copy for `grep`. A closing ticket must be tracked or staged (`git add`) before the done-checker's `registry_entry_regenerated` check can see it.
```
(The next bullet, "Always stage `agent-working/agent-monitoring/` ...", is unchanged.)

### CLAUDE.md, Graphify Integration, line 372
BEFORE (verbatim):
```
- `docs/REGISTRY.yaml` is the authoritative flat index of all tagged docs and closed tickets. Query it (e.g. by `related_code_areas` or `layer`) with `grep` or `python3 -c 'import yaml; ...'` before scanning raw directories. Regeneration on ticket close is automatic (see "After Work" above); run `make docs-registry` manually only to preview an up-to-date registry mid-session, e.g. after adding new docs before any ticket has closed.
```
AFTER:
```
- `docs/REGISTRY.yaml` is the flat index of all tagged docs and closed tickets, generated locally and not committed. Query it (e.g. by `related_code_areas` or `layer`) with `python3 tools/registry_query.py` or `registry_cache.registry_entries()` before scanning raw directories; to `grep` the file, run `make docs-registry` first (it writes the ignored local copy).
```

### delivery_process.md l.175-186 ("Running `done_checker_static.py` by hand")
BEFORE (verbatim, lines 175-186):
```
The CLI is a read-only gate: it never writes a tracked file. The registry check generates
`docs/REGISTRY.yaml` to a temp path and reads the on-disk file, reporting a stale file rather than
rewriting it. The Finalize step that does regenerate it is `--regenerate-registry` on the CLI
(or `make docs-registry`); the formal pipeline's own call regenerates by default.

Every regeneration (`generate_registry.py`, `make docs-registry`, the post-merge hook, the closure
tool, Finalize) indexes only files git tracks or has staged, so an untracked draft under `docs/` or
`agent-working/tickets/` never reaches a committed registry. A `git archive` export or any root that
is not a git top level is indexed as before. A closing ticket that is not yet committed reaches the
registry in two ways: the closure tool and the Finalize check pass it (and its stored artifacts) as
`include`, and `generate_registry.py --include-untracked PATH` does the same by hand. For a bare
`make docs-registry`, `git add` the closing ticket first.
```
AFTER:
```
The CLI is a read-only gate: it never writes a tracked file. The registry check generates the registry to a temp path, with the closing ticket and its stored artifacts passed as `include`, and reads that; it never reads `docs/REGISTRY.yaml` (an ignored local copy). `--regenerate-registry` is accepted and does nothing.

Every regeneration (`generate_registry.py`, `make docs-registry`, the loader) indexes only files git tracks or has staged, so an untracked draft under `docs/` or
`agent-working/tickets/` never reaches the registry. A `git archive` export or any root that
is not a git top level is indexed as before. A closing ticket that is not yet committed reaches the
check through `include`; for a bare `make docs-registry`, `git add` the closing ticket first.
```

### delivery_process.md l.498 (one bullet)
BEFORE (verbatim, whole bullet):
```
   - **Predict GitHub's mergeability with a text merge, never with the registry driver that keeps our side.** `git merge-tree --write-tree origin/main HEAD` reports what GitHub will see. A local merge or merge-tree that runs the registry driver (`merge.registry-regen.driver true`, which keeps our side) reads clean and proves nothing, because GitHub never runs that driver (shown on #589: clean locally, `CONFLICTING` on GitHub). What each tool runs: `tools/delivery/merge_ready.py` and `tools/delivery/verify_record.py` predict GitHub's merge with a text merge of `docs/REGISTRY.yaml` (`merge.registry-regen.driver=git merge-file %A %O %B`), as GitHub does; `tools/delivery/resync_main.sh` keeps the empty driver on purpose (#1129): there `docs/REGISTRY.yaml` always conflicts and is regenerated from the merged tree, never text-merged, because a text-merged registry can come out clean but wrong when both sides add entries, and any other conflict aborts the resync. A `docs/REGISTRY.yaml` conflict is still fixed by the plain local merge of `origin/main` plus a push, where the driver or `make docs-registry` regenerates it.
```
AFTER (whole bullet; the sentences from "`tools/delivery/resync_main.sh` keeps the empty driver on purpose" to the end are replaced, matching P9):
```
   - **Predict GitHub's mergeability with a text merge, never with the registry driver that keeps our side.** `git merge-tree --write-tree origin/main HEAD` reports what GitHub will see. A local merge or merge-tree that runs the registry driver (`merge.registry-regen.driver true`, which keeps our side) reads clean and proves nothing, because GitHub never runs that driver (shown on #589: clean locally, `CONFLICTING` on GitHub). What each tool runs: `tools/delivery/merge_ready.py` and `tools/delivery/verify_record.py` predict GitHub's merge with a text merge of `docs/REGISTRY.yaml` (`merge.registry-regen.driver=git merge-file %A %O %B`), as GitHub does; `tools/delivery/resync_main.sh` has no registry step: it merges `origin/main` and any conflict aborts the resync, naming the file, with the modify/delete recipe for `docs/REGISTRY.yaml` in its message. The `-c merge.registry-regen.driver=...` flag in `merge_ready.py` and `verify_record.py` is now inert (`.gitattributes` has no `registry-regen` line) and is kept only for branches cut before the landing. A branch cut before the registry was untracked meets one modify/delete conflict on `docs/REGISTRY.yaml` at its first merge of main: `git rm --cached docs/REGISTRY.yaml`, `git commit --no-edit`, push. There is no registry conflict otherwise.
```

### delivery_process.md l.562-564 (check E)
BEFORE (verbatim):
```
   Check E (`TCK-20261024-PRE-PUSH-WARNS-ON-A-STALE-DOCS-REGISTRY`) runs `python3 tools/generate_registry.py --check` only when the
   branch diff touches a `.md` under `docs/`, the tickets or the stored artifacts, and adds one advisory line naming
   `make docs-registry` when `docs/REGISTRY.yaml` is stale (exit 2); any other result or a timeout says nothing.
```
AFTER: the three lines are deleted (the pre-push hook no longer checks the registry); the "Check G" paragraph that follows is unchanged.

### docs/README.md l.107-155 (the whole "The doc registry" section, down to the next heading "### Artifact index pages" at l.156)
BEFORE (verbatim, lines 107-155):
```
### The doc registry

`docs/REGISTRY.yaml` is a flat machine-readable index of all tagged docs and closed tickets. It is committed to git so agents can query it without running the script.

```bash
make docs-registry         # Regenerate docs/REGISTRY.yaml
make docs-registry-check   # Verify the committed file matches a fresh regeneration (no write)
```

**Merge conflicts on `docs/REGISTRY.yaml`** (as of `TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX`):
because this file is a full-file rewrite on every ticket close, concurrent branches regenerating it
independently used to conflict on nearly every merge. Run `make setup-merge-drivers` once, from any
worktree (it installs repo-wide, one-time — see `.gitattributes`'s `docs/REGISTRY.yaml
merge=registry-regen` entry): a merge driver plus a `post-merge` git hook then regenerate the file
automatically after a real `git merge`, with no manual step (`post-merge` hooks only fire on an
actual merge, not `git rebase` or `git cherry-pick`). If the driver isn't installed, a conflict on
this path still fails loudly — an ordinary 3-way merge conflict, git's normal behavior for an
unconfigured `merge=` attribute — rather than silently keeping one side; resolve it the same way as
before: take either side and rerun `make docs-registry`. A CI test
(`tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`,
the same `--check` logic `make docs-registry-check` runs) catches a stale or badly-resolved copy
either way.

Each entry is either a `doc` entry or a `ticket` entry (with `artifact_files` listing investigation/plan/test_plan if they exist):

```yaml
- type: doc
  path: docs/mechanics/02_combat_laws.md
  title: Combat Laws
  status: authoritative
  layer: mechanics
  authority: P0
  ...

- type: ticket
  path: agent-working/tickets/done/TCK-YYYYMMDD-FEATURE-NAME.md
  ticket_id: TCK-YYYYMMDD-FEATURE-NAME
  title: "Feature Name"
  date: "2026-06-06"
  artifact_files:
    - agent-working/stored_artifacts/TCK-YYYYMMDD-FEATURE-NAME/investigation.md
    - agent-working/stored_artifacts/TCK-YYYYMMDD-FEATURE-NAME/plan.md
    - agent-working/stored_artifacts/TCK-YYYYMMDD-FEATURE-NAME/test_plan.md
  related_code_areas:
    - src/core/foo.py
```

Agents query the registry to find relevant docs without reading 500+ files. The `investigator` agent uses `related_code_areas` overlap to surface prior work; `mechanics-auditor` and `architecture-reviewer` use it to find P0 authoritative docs for a given layer.

```
AFTER (lines 108-128, the registry paragraph, the code block and the merge-conflict section, are replaced by the paragraph below; lines 129-155, the entry-format text from "Each entry is either a `doc` entry ..." to the end, are unchanged):
```
### The doc registry

`docs/REGISTRY.yaml` is a flat machine-readable index of all tagged docs and closed tickets. It is generated, ignored by git and not committed; readers load it through `tools/registry_cache.py` (a per-worktree cache rebuilt when its inputs change). `make docs-registry` writes the local copy for `grep`. There is no merge driver, hook or CI check for it.

```bash
make docs-registry         # Write the ignored local copy docs/REGISTRY.yaml (for grep)
```
```
(`make docs-registry-check` and the "Merge conflicts on `docs/REGISTRY.yaml`" section go.)

### Test
Drop `tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`: it compares the generator with the committed file, which no longer exists. `test_registry_exits_zero_on_real_docs_tree` stays.

## Acceptance map
AC1 the owner's yes logged on #1093 before Implement (this ask). AC2 test_plan.md "Two closing PRs stay mergeable". AC3 P2 + test. AC4 P10 wording says to run `make docs-registry` before `grep`.

## Revert path
Revert the PR, then `make docs-registry`, `git add -f docs/REGISTRY.yaml` (and remove the `.gitignore` line, restore `.gitattributes` and the hooks via the revert) and commit: the file is tracked again.
