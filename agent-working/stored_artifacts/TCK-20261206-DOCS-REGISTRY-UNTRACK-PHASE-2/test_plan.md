---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan: untrack docs/REGISTRY.yaml (Phase 2)

Written at plan stage; nothing run. Tests run on CI through a draft PR; a local run needs rpg-planner's host slot first (no src import is needed for tests/tools and tests/integrity, but the rule is the rule).

## AC2: two ticket-closing PRs stay MERGEABLE in sequence (driverless text merge)
Harness (a script under /mnt/data2/tmp-u24/, kept as evidence). It calls `record_hand_orchestrated_closure.py` (a tools script), so rpg-planner's host slot is asked first. It runs in a scratch worktree only, never the seat worktree; the scratch worktree is deleted afterwards (planner-decided, OK'd by the planner).
- Merge flag, BOTH arms: `-c 'merge.registry-regen.driver=git merge-file %A %O %B'` (a real 3-way text merge, as GitHub does). Never the empty driver (`-c merge.registry-regen.driver=`): it over-reports conflicts, and never `true`, which hides them.
1. Phase-2 arm. Scratch worktree W0 at the Phase-2 head (registry untracked, `.gitattributes` without the driver line). Head A: from W0, move todos ticket A to done/ with a closure-shaped change (ticket file, monitoring shard line, working_log row via the writer; with P3 the closure writes no registry). Head B: the same for ticket B. `git merge-tree --write-tree W0 A` must exit 0; land A as a merge commit M1; `git merge-tree --write-tree M1 B` must exit 0.
2. Control arm (must be able to fail). Same two heads built on the pre-Phase-2 main (file tracked; each closure regenerates it), with A and B chosen so their registry entries really collide: adjacent sort position and the header count lines (entry count line differs on both sides). Same flag. The second merge-tree must report `CONFLICT (content): Merge conflict in docs/REGISTRY.yaml`. If the control merges clean, the harness proves nothing and AC2 stays open (do not weaken the control to make it fail).
3. Record exit codes and the conflict lines in the ticket's Test Summary. The first two real closes after the landing, merging without a re-sync, are the second proof.

## Unit and integration tests
- done_checker_static: an on-disk stale `docs/REGISTRY.yaml` that lacks the ticket must not change the verdict (permanent test, planner R2); a ticket closes with `docs/REGISTRY.yaml` absent from the tree (PASS); a ticket not in done/ FAILs; a ticket in done/ but untracked and unstaged FAILs (AC3); `--regenerate-registry` accepted, writes nothing.
- record_hand_orchestrated_closure: no `docs/REGISTRY.yaml` is created or modified by a closure; working_log row still written once.
- registry_cache / registry_query on a tree with no `docs/REGISTRY.yaml`: loader generates, entries non-empty.
- codebase_health_baseline: `measure_registry_size` reads the cache copy; with `RegistryUnavailable` it reports "not measured" and never `(0, 0)`; snapshot label unchanged.
- pre_push_advisory_hook: no registry advisory on a docs push (check E gone); other checks unchanged.
- post-commit-reindex hook: reindex opt-in cases unchanged; no registry block.
- resync_main.sh (P9): a clean merge commits; a conflict aborts and names the file; a branch carrying the file gets the modify/delete recipe in the message.
- `.gitattributes`: still marks the monitoring shards and working_log `merge=union`; no `registry-regen` line.
- Kept green untouched: tests/unit/tools/test_registry_resync_skip.py, tests/static/test_ci_registry_resync_skip_jobs.py (AC: out of scope, they must not need an edit).

## Mutants (by hand, once)
(M-1, done_checker reading the on-disk file, is now the permanent stale-file test above.) M-2 closure tool still writes the file: the no-write test red. M-3 `measure_registry_size` returns `(0, 0)` on unavailable: red. M-4 check E left in: advisory test red. M-5 control arm built on the untracked tree: it must not report a conflict (so it is built on the tracked tree).

## Scope of runs (AC6 style; re-grep at implement time)
tests/tools/{test_done_checker_static,test_close_sequence_repairs,test_post_close_check,test_record_hand_orchestrated_closure,test_closure_recorder_folded_phases,test_generate_registry,test_post_commit_reindex_opt_in,test_delivery_pre_push_advisory,test_delivery_resync_main,test_delivery_merge_ready,test_delivery_verify_record,test_registry_cache,test_registry_query,test_premise_staleness_check,test_concern_investigator_agent_definition}.py, tests/integrity/, tests/unit/tools/{test_route_scope,test_registry_resync_skip}.py, tests/static/test_ci_registry_resync_skip_jobs.py, tests/codebase/{test_codebase_health_baseline,test_code_health_impact,test_pr_impact_report}.py, tests/agent_replay/test_defect_detectors.py. Plus every file `git grep -l` names for each changed module. Mypy and ruff on touched modules (fresh MYPY_CACHE_DIR).
