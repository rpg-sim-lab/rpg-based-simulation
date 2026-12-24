---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE
phase: done
date: 2026-11-21
tags: [testing]
---

# TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE

## Title
Lower the complexipy ceilings that the 8.3.0 rescore left with slack, and record that every complexipy bump needs a two-version score diff

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Request Summary
Dependabot #981 bumps complexipy 8.0.1 -> 8.3.0, a minor version, so the major-only Dependabot ignore does not hold it back. On 2026-11-21 codebase-planner ran both versions with uvx on the same src/ tree. Both see the same 4050 functions and no symbol changes name. 9 scores change, all of them down: EntityUpdate.is_noop 86->18, SemanticEntityIndexService.get_indexes 30->25, nearest_serving 10->8, DetourSuggestionSystem.suggest_detours 25->24, StrategicIntelligenceSystem.fused_strategic_pass 425->424, three Patch.is_noop methods 3-4->2, and _abandonment_events 5->4. CI stays green, but 4 rows in code_health_exceptions.jsonl (main c540a0b17) are left with a ceiling above the measured value: src/core/updates.py EntityUpdate.is_noop (86), get_indexes (30), suggest_detours (25) and fused_strategic_pass (438). A looser gate than the code is the ratchet loosening, so it is closed straight after the merge. lead-planner agreed this plan (#981 merges as-is; no push to the Dependabot PR).

## Scope
1. After #981 merges, on a tree synced to that main, run `python3 -m codebase.health tighten` with complexipy 8.3.0 (the locked version). Commit only what it lowers. Expect at least the 4 rows above. Any row that is lowered and not in this list gets a line in the Completion Summary.
2. Add a short note where the code-health tooling versions are documented (the code-health section of docs/guidelines/python_code_standard.md or the roadmap's tooling row): a complexipy bump, minor or patch included, is checked by scoring src/ with both versions and diffing per function before merge. A rise blocks the bump unless it is re-baselined with a reason. A fall is followed by `tighten`.

## Out of Scope
- Raising any row.
- The other tools' versions.
- Re-keying (see TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS).

## Acceptance Criteria
- No complexipy row's ceiling is above its 8.3.0 measured value after the tighten, and no value or ceiling goes up.
- `python3 -m codebase.health check` is clean on the committed tree, run last.
- The two-version-diff rule is written in the doc named in Scope 2.

## Related Tickets
- TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS
- TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP (the same tool-bump drift pattern, for pyrefly)

## Related Docs
- docs/guidelines/python_code_standard.md
- docs/plans/codebase_health/python_code_craft_roadmap.md

## Related Stored Artifacts

## Related Code Areas
- codebase/baselines/code_health_exceptions.jsonl
- codebase/health/ratchet.py (`tighten`)

## Assumptions / Open Questions
- Blocked on #981 merging (owner's merge). #981 merged; the 11-21 hold ended when #1275, #1284 and #1276 reached main (lead-planner, 2026-12-24).

## Durable state, lifecycle and clocks
No simulation state. code_health_exceptions.jsonl is written only by `codebase.health` (registry.py).

## Implementation Notes
- 2026-11-21, owner one-off (#715, via lead-planner): codebase-planner implements this by hand. The shared .venv carries complexipy 8.0.1 and ruff 0.17.0, so tighten/check ran from a scratch venv at the locked versions (complexipy 8.3.0, ruff 0.17.5, ast-grep-cli 0.51.3), pinned to cores 0-3.
- `tighten` applies all accumulated slack, not only the rescore: on main 1708ba481 that is 107 rows lowered (complexipy 29, line_count 48, ruff 29, jscpd 1) and 26 rows deleted as gone (the gone rows counted on 11-20). There are 0 increases, 0 new rows, and no other field changes. Rows: 3543 -> 3517.
- HOLD: the births branch (d3401ba43, behind main) would fail 2 of the lowered rows because it uses their current slack: `CatalogRepository.load_all` 161 > 158, and `src/core/state.py` module 1660 > 1653. RPG-first, so the push waits until births merges, and then `tighten` is re-run on that main; this commit is superseded then.
- 2026-12-24 redo (owner #1093 8004243369; lead-planner gave the host slot after #1275 merged at 216a2315e): the 11-21 commit 02b86222e was not reused. On main 20ab251a5+ (branch merge c70bed911) a scratch venv /data/vboxuser/tmp/codebase-tighten-venv at the locked versions (complexipy 8.3.0, ruff 0.17.8, ast-grep-cli 0.51.4; jscpd 5.4.0 via npx) ran `scan` under MemoryMax=3G and `taskset -c 0-3` (9 s). `tighten --from` was checked dry first: it refused on 97 gone rows, so each gone file was checked. 94 are in files that still exist (the violations were paid down); 3 files were deleted on main (src/world/regional_sovereignty.py, src/world/reproduction_humanoid.py, src/engine/combat_rewards.py, by #1185, #1019 and #1278). A spot check with ruff confirms camp.py C901/PLR0912 are gone. Applied with --yes.
- Doc note added to docs/guidelines/python_code_standard.md (two-version diff for every complexipy or ruff bump).

- Open-PR check (lead-planner, 2026-12-24): each of the six open RPG PRs was merged with this head in a scratch tree (git merge-tree, then archive) and checked with the scan venv: #1312 dafd3745a, #1314 a9934f892, #1316 1f0914bc7, #1318 local 2df2b8a85, #1320 local 8f0b60107, #1322 6d84c645a. Five went over a lowered ceiling by 1-8. For those 9 rows, main's present row is kept byte for byte (no raise): MovementSystem._resolve_move_ladder complexipy and function-length (#1312); src/worldassembly/resolver.py module-length and CompileProfileResolver.resolve function-length (#1314); src/observability/event_shapers.py module-length (#1316); ResourceTransactionResolver.resolve function-length (#1320, the P0 coin fix); TacticalDecisionSystem class-length, evaluate_entity_intent complexipy and function-length (#1322). After that all six merges check OK (0 blocking new or worse). The next tighten lowers these 9 once those PRs have merged.

## Test Summary
- 2026-12-24 redo: rows 3544 -> 3447; 182 lowered by tighten (173 after the open-PR check kept 9 at main's value) (complexipy 44, line_count 74, ruff 61, ast_grep 2, jscpd 1), 97 deleted as gone (ruff 53, complexipy 19, line_count 18, ast_grep 5, jscpd 2); 0 added, 0 raised, only `value` and `ceiling` change. The 4 rescore rows: EntityUpdate.is_noop 18, get_indexes 25, suggest_detours 24, fused_strategic_pass 397. Fresh `codebase.health check` (run last, scratch venv): OK, 0 blocking new or worse, 4 report-only jscpd rows (2 new, 2 worse, as on main). `import_contracts ci` (import-linter 2.18): 17 kept, 0 broken. tests/codebase -m "not slow" serially: 682 passed, 8 skipped. With -n 4, 4 tests that run make targets failed under contention (test_codebase_health_baseline x2, test_pr_impact_report); each passes serially.
- `codebase.health check`: OK (0 new or worse among blocking rows; 4 report-only jscpd rows on main). `import_contracts ci`: 17 kept, 0 broken. tests/codebase -m "not slow": 546 passed (with basetemp outside the repo: a basetemp inside the worktree fails test_non_git_root_falls_back_to_directories, an environment artefact).

## Files Changed
- codebase/baselines/code_health_exceptions.jsonl (written by `tighten` only)
- docs/guidelines/python_code_standard.md (two-version diff rule for every ruff or complexipy bump)

## Completion Summary
Done on main 20ab251a5+: 173 slack ceilings lowered and 97 paid-off rows removed, with no rise (9 more rows stay at main's values so six open RPG PRs still pass; next tighten); the four rescore rows sit at their 8.3.0 values. The 11-21 list of 4 is a subset; the other 178 lowered rows are accumulated paydown since 11-21, listed by `tighten` output in the PR. The two-version-diff rule is in the code standard.
