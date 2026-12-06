---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS
phase: done
date: 2026-12-06
tags: [delivery, process-improvement]
---

# TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS

## Title
docs/REGISTRY.yaml stops making every queued PR conflict after each merge

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Request Summary
Owner R1, #1045 7451903965 (logged by lead-planner-u24, 2026-12-06): agent-working (u24) gets a ticket to stop `docs/REGISTRY.yaml` from conflicting between PRs. Each merge leaves every queued PR CONFLICTING on that one file, so each needs an S7 re-sync, a fresh CI run and a new pinned merge command. On 12-06 that meant 4 PRs (#1068-#1071), about 4 extra rounds per merge in the queue. The design options are scoped here. Any CLAUDE.md, delivery_process or CI-test change goes back to the owner as its own ask, through the lead.

## Scope
Phase 0 (this filing): every reader, the options and a recommendation (below), sent to the lead as the plan. Implementation waits for the owner's pick.

Phase 1 (if B is picked; no owner ask) is split by the lead's D1 ruling (#1045 7460363092): **1a** (this ticket closes as Phase 1a; agent-working; the loader, its tests, `premise_staleness_check`, `tools/registry_query.py`; `tools/hybrid_retrieval.py` was dropped from 1a after CI, see Completion Summary) and **1b** (`tools/hybrid_retrieval.py` and the two `codebase/reports` readers, which wait for codebase-planner's OK; Phase 2 waits for 1b). Moved out of this ticket when it closed: 1b is TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS; Phase 2 is TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2; the route ownership follow-up is TCK-20261206-SESSION-ROUTE-OWNS-REGISTRY-AND-SEARCH-TOOLS. Add one shared loader, `tools/registry_cache.py`.
- `load_registry()` returns the entries, and `ensure_registry()` returns a path.
- It regenerates with `generate_registry()` when the file is missing or stale. "Stale" means a fingerprint of the generator's inputs has changed: `git ls-files -s` over its source roots plus the generator's own blob id, kept in a sidecar file.
- Route every direct reader below through it. The file stays committed during Phase 1, so behaviour doesn't change.

Phase 2 (an owner ask through the lead; lands only when no open PR carries REGISTRY):
- `git rm --cached docs/REGISTRY.yaml` and add it to `.gitignore`. The path stays the same, so `grep` on it keeps working once the loader has written it.
- done_checker's `registry_entry_regenerated` checks the closing ticket's entry in a fresh in-memory generation, not in a committed file.
- Drop the no-drift CI test, `TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`. The "real tree generates with rc 0" test stays.
- Wording changes in CLAUDE.md (After Work's "stage REGISTRY" lines and the driver paragraph) and in delivery_process.md.
- Retire the merge driver and the post-merge/post-commit regen hooks, plus the pre-push stale-registry advisory (check E).
- record_hand_orchestrated_closure stops writing the file into the commit.

## Out of Scope
- Any open PR carrying `docs/REGISTRY.yaml` at Phase 2 time: no change to them. Phase 2 lands only on an empty queue of such PRs, because untracking the file gives any PR still carrying it a one-time modify/delete conflict. (The #1068-#1071 queue named at filing has drained.)
- Retiring the registry re-sync gate (`tools/test_architecture/registry_resync_skip.py`) and its CI jobs. That gets its own ticket once Phase 2 shows REGISTRY-only re-syncs have stopped.
- Monitoring shards and working_log.csv: their `merge=union` path is a separate mechanism.
- The parse helpers other tools import from `generate_registry.py` (parse_body_section and the like). They don't read the file and are unchanged.

## Acceptance Criteria
1. The plan lists every reader of the committed file (below), with its Phase 1 change. MET for all rows (plan.md section 5); rows 2 (hybrid_retrieval, dropped after CI) and 4-5 (the two codebase readers) are carried to TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS, not met here.
2. Phase 1: every direct reader goes through the loader. Tests cover four cases: a missing file, a stale fingerprint, a fresh file that is not regenerated, and a generator failure (the reader gets a clear error, never an empty registry that looks valid).
3. CARRIED to TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 (its AC2), not met here. Phase 2 (after the owner's yes): two PRs that each close a ticket, merged one after the other, leave the second PR MERGEABLE on GitHub with no re-sync. Shown with real PRs, or with a driverless `merge-tree` of both heads onto main.
4. done_checker still fails a close whose ticket has no entry in the generated registry, for example a closing ticket that is absent from done/, or not tracked/staged. (Reworded in Implement, per the planner's ruling and the lead's OK #1045 7460401542: a ticket with bad frontmatter still gets a default entry, so it was never an example.)

## Related Tickets
- TCK-20260912-REGISTRY-YAML-MERGE-CONFLICT-TAX: shipped the local merge driver (its Option A). It recorded B ("stop committing") as rejected for the size of the change; that reason is weighed again here.
- TCK-20260925-CLAUDE-MD-REGISTRY-DRIVER-SERVER-SIDE-CAVEAT and TCK-20261111-CLAUDE-MD-REGISTRY-DRIVER-WORDING: the driver never applies to GitHub's server-side merge.
- TCK-20261015-REGISTRY-DETERMINISTIC-OUTPUT: the output is byte-deterministic, so a regenerated cache is safe.
- TCK-20261024-PRE-PUSH-WARNS-ON-A-STALE-DOCS-REGISTRY.
- TCK-20260924-MONITORING-SHARD-SQUASH-MERGE-CONFLICT-AVOIDANCE: `merge=union` doesn't survive GitHub squash merges either.

## Related Docs
- CLAUDE.md (After Work; Graphify Integration; Proactive Tool Use, "REGISTRY.yaml exists" row)
- docs/guides/delivery_process.md
- docs/README.md ("The doc registry")

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS/ (plan.md, investigation.md, test_plan.md)

## Related Code Areas
These read the committed file directly. Checked on origin/main 096cd7414 with `git grep`, after search_docs.
- `tools/registry_query.py` reads it by default (`--registry`).
- `tools/hybrid_retrieval.py` loads and caches it by `path`.
- `tools/gate_checks/premise_staleness_check.py` reads `_REGISTRY_PATH`.
- `codebase/reports/code_health_impact.py` and `codebase/reports/pr_impact_report.py` read `load_registry_entries` (the `related_code_areas` field).
- `codebase/reports/codebase_health_baseline.py` and `codebase_health_snapshot.py` use the file's size and line count as a metric; that metric gets retired or recomputed.
- `tools/gate_checks/done_checker_static.py` regenerates the file and checks the entry (`check_registry_entry_regenerated`, `run_finalize_selfcheck`).
- `tools/agent-monitoring/record_hand_orchestrated_closure.py` writes it at close.

These name the path without reading it:
- `tools/delivery/pre_push_advisory_hook.py` (check E);
- `tools/hooks/registry_post_merge_regen.sh` and `tools/hooks/post-commit-reindex.sh`;
- `.gitattributes` (`merge=registry-regen`);
- Makefile targets `docs-registry`, `docs-registry-check` and `setup-merge-drivers`;
- `tools/gate_checks/docs_search.py` (excludes it);
- `tools/agent_replay/defect_detectors.py` (exempts it);
- `tools/agent_codex_pilot_entrypoint/preparation.py` (lists it);
- `.claude/workflows/implement-ticket.js` (Finalize).

Tests:
- `tests/tools/test_generate_registry.py::TestRealDocsTree` contains the no-drift test (CI);
- `tests/integrity/test_registry_merge_driver.py`;
- the done_checker and close-sequence tests, which use tmp fixtures and are unaffected.

The knowledge index doesn't read it: there are no hits in `tools/knowledge_search.py` or the search tools.

## Assumptions / Open Questions
- **Decision (owner, #1045 7452132670, 2026-12-06): option B.** Phase 1 dispatches to agent-working-implementer-u24 after #1071 merges, RPG first on the host. Phase 2 is its own owner ask via lead-planner-u24, landing only on an empty PR queue.
- **Option A (main regenerates after merge) is blocked as things stand.** Ruleset 14220945 (protect_branches, the default branch) has an `update` rule whose only bypass actor is the admin role. So a workflow's GITHUB_TOKEN cannot push the regenerated file to main. A workflow (or later the machine account) would have to be added as a bypass actor; that is an owner ruleset change, tied to the machine account deferred at #715 6889318166 item 1.
- Generation time on a full checkout: the pre-push hook calls it "a few seconds" (offline). It is not measured here (RPG first on the host); Phase 1 times it once.
- Churn on main: 203 commits touched the 2.85 MB file between 2026-11-06 and 2026-12-06 (`git log --since`). Untracking it also stops that history growth.

## Durable state, lifecycle and clocks
N/A: no src change. The generated file becomes a local cache. It is rebuilt from tracked sources and has no state of its own.

## Problem
`docs/REGISTRY.yaml` is a generated file committed by every closing PR. GitHub's server-side merge never runs the local regen driver, so each merge leaves every other queued PR CONFLICTING on it. Each of those PRs then needs an S7 re-sync, a fresh CI run and a new pinned merge command.

## Approach
The options weighed:
- **(A) PRs stop carrying the file; main regenerates it after merge.** Blocked by the ruleset unless the owner adds a bypass actor. It also adds a bot commit of a 2.85 MB file per merge, and the file is stale between a merge and its regen.
- **(B) Recommended: stop committing it; one shared loader regenerates a local cache on demand.** It ends the conflicts outright, needs no ruleset or bot change, and stops the history churn. The earlier objection (size of the change) is met by Phase 1: one loader, about 8 readers, with no behaviour change while the file is still committed.
- **(C) Shard it**, for example one file per closed ticket plus per-directory doc shards. That cuts ticket conflicts, but two PRs touching docs in the same directory still conflict. It adds about 4.4k files, and every reader has to glob.

## Revert Path
- Phase 1: revert the loader PR; readers go back to opening the file.
- Phase 2: revert the PR, which re-tracks the file, after one `make docs-registry`.

## Implementation Notes
Phase 1a (lead's D1 split, #1045 7460363092; plan OK #1045 7460401542; planner review of the code APPROVE with F1-F3, folded in).
- New `tools/registry_cache.py`: `registry_entries()`, `ensure_registry()`, `fingerprint()`, `RegistryUnavailable`. The cache is `<git-dir>/registry-cache/<fingerprint>.yaml`, written to a tmp file then `os.replace`; N = 2 files, pruned by the module itself (self-managed cache). A file that vanishes between resolve and open is a cache miss (one retry); a damaged copy is dropped and regenerated once; a failure is always `RegistryUnavailable`, never `[]`. Generation runs as a child process (the generator's stdout/stderr redirection is process-global, which is unsafe with two threads). No `.git`: regenerate once per process into a temp dir, never trust a tracked file. One module under both import names (`registry_cache`, `tools.registry_cache`).
- Readers in 1a: `tools/gate_checks/premise_staleness_check.py` (NOT RUN, exit 3, on `RegistryUnavailable`), `tools/registry_query.py` (exit 1 with the reason). `tools/hybrid_retrieval.py` (`load_default_registry_index()`) was written and tested, then dropped from this PR after CI: three 2026-08-02 decision tests pin its sha256, so it moved to TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS (owner ask for the pins). The tracked `docs/REGISTRY.yaml` is untouched by the loader; the explicit writers and the done_checker, size-metric, hook and pre-push paths are unchanged (plan section 5).
- Deviations from the ticket's wording, both accepted in review R1: the cache is content-addressed with no sidecar, and it lives in the git dir, so there is no `.gitignore` edit.
- AC4's example was reworded: a ticket with bad frontmatter still gets a default entry, so the close fails only when the ticket is absent from done/ or not tracked or staged.
- Measured (S9 #1045 7460363092): one full regeneration takes 3.2 to 3.9 s, 69 MB peak.

## Test Summary
Head cec7cf7d9768c8b2545fa5e2548682f23198cce2; host runs under rpg-planner's GO with busy_gate v4; outputs under /mnt/data2/tmp-u24/registry_cache/.
- Run 1 (62af1052a, run1/): test_registry_cache 29 passed; premise 23; registry_query 12; hybrid_retrieval 15 passed 1 skipped; done_checker_static 189 passed; test_generate_registry 70 passed 1 failed (this branch's own stale tracked registry, fixed by `make docs-registry` in d2941b4e4).
- Run 1b (2d1290e03, run1b/): test_registry_cache 35 passed; premise 23; registry_query 12; hybrid_retrieval 15 passed 1 skipped; test_generate_registry 71 passed; mypy rc 2 (one file under two module names, fixed in cec7cf7d9).
- Run 2 (cec7cf7d9, run2/): registry_cache, premise, registry_query, hybrid 85 passed 1 skipped; tests/architecture 262 passed; mypy 13 errors (inspected: none on lines this PR changed; 12 identical to main's, the 13th is tools/generate_registry.py:514, reported only because registry_cache.py now imports that file; generate_registry.py is byte-identical to main).
- Run 3 (cec7cf7d9, run3/): 16 mutants of registry_cache.py, all killed; `make code-health` (venv-sync2 python) rc 0 "OK: 3 new, 2 worse, 136 improved, 47 gone, 3358 unchanged (5 report-only)", all jscpd report-only in untouched src/.
- Timings: fingerprint() 86 to 91 ms; a cache hit 89 ms; registry_entries() 3.2 s (YAML parse). (The hybrid per-call timing of 86 to 91 ms belongs to the hunk that moved to TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS.)
- Runs 1 to 3 above were taken with the hybrid hunk in the tree (hybrid counts in them belong to the old head). Run 4 (head 6a288a89cee2cb25fbbd695966e5fdd3ff0bd877, hybrid hunk dropped; 17:38:54Z to 17:42:03Z, busy_gate v4 rc 0; run4/): test_registry_cache 33 passed; the three pin tests 13 passed 1 skipped (exact_lookup_convention), 9 passed (context_kind_priority), 11 passed (stored_artifact_kind); test_hybrid_retrieval 15 passed 1 skipped; test_context_packet_assembler 16; test_retrieval_cache 61; test_retrieval_events 36; premise 23; registry_query 12; test_create_tickets_tag_scope 6; 15 of 15 mutants killed (0 survived). mypy (mypy 2.4.0, not the 2.4.1 pin) on registry_cache.py, registry_query.py and premise_staleness_check.py: 12 errors, none on lines this PR changed (inspected). Main's 3 files give 12 too; the one difference is that tools/generate_registry.py:514 is reported here only because registry_cache.py imports that unchanged file, and tools/hybrid_retrieval.py:217 is reported on main only because this branch no longer checks that file.
- The two real-tree premise tests and the premise CLI now regenerate into the running checkout's own `<git-dir>/registry-cache` (about 3.5 s cold, bounded to 2 files).

## Files Changed
- tools/registry_cache.py (new); tools/gate_checks/premise_staleness_check.py; tools/registry_query.py (tools/hybrid_retrieval.py is NOT changed: dropped after CI)
- tests/tools/test_registry_cache.py (new); tests/tools/test_premise_staleness_check.py (comment only)
- docs/REGISTRY.yaml (regenerated); this ticket and its stored artifacts (plan, investigation, test_plan); W49 shards

## Completion Summary
Phase 1a shipped: one shared loader (`tools/registry_cache.py`); `premise_staleness_check` and `registry_query` read the registry through it (2 readers in 1a); the tracked `docs/REGISTRY.yaml` is untouched, so behaviour with the file committed is unchanged. The remaining scope is split out by id: Phase 1b is TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS; Phase 2 is TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 (blocked on 1b, its own owner ask, and an empty queue); the route ownership follow-up is TCK-20261206-SESSION-ROUTE-OWNS-REGISTRY-AND-SEARCH-TOOLS. AC1 rows 4-5 and AC3 are carried to those tickets, not met here.
Known gap: Phase 1 alone does not reduce conflicts. The file stays tracked and every PR still carries it; 1a is the seam that makes Phase 2's untracking a no-behaviour-change step.
Known gap: `tools/gate_checks/premise_staleness_check.py` and `make premise-staleness-check` used to always exit 0 and can now exit 3 (NOT RUN) when the registry cannot be built.
Known gap: the two real-tree premise tests and the premise CLI regenerate the registry into the running checkout's own `<git-dir>/registry-cache` (about 3.5 s cold, at most 2 files); CI runners and seats pay it once per tree state.
Known gap: the `hybrid_retrieval` hunk moved to TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS: three 2026-08-02 decision tests pin its sha256 (test_exact_lookup_convention_decision, test_context_kind_priority_decision, test_stored_artifact_kind_decision, each `::test_no_code_changes_to_named_tools_modules`), and changing it needs an owner OK to rehash or retire those pins. CI at 37dcf64a4 failed on them; this PR drops the hunk (lead's option A, #1045 7461446384).
Known gap: Phase 1b (TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS) and Phase 2 (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2) are open; until 1b lands, `hybrid_retrieval` and the two `codebase/reports` readers still read the tracked file.
Known gap: the local mypy check on tools/ is not a CI gate (CI runs `mypy src/` only), ran on mypy 2.4.0 against the 2.4.1 pin, and reports 12 errors on the three remaining sources, none on lines this PR changed (inspected line mapping plus a run on main's files).
