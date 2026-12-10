---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY
phase: done
date: 2026-12-08
tags: [delivery, process-improvement]
---

# TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY

## Title
A script picks each PR's delivery route (R0-R3) from its diff and reports it on the PR, report-only

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
The owner adopted delivery routes sized to the change (direction #1045 7505730069; answers 7506452892 to ask 7506417623). The routes are R0 no-code, R1 small, R2 medium and R3 heavy. A script picks the route from the pushed diff, never an LLM's judgement, and it only escalates. The owner chose variant B triggers (Q2: R3 keeps the parity-cited-symbol trigger, 56% of src PRs). This ticket is router v1: push time, report-only. Filed by agent-working-planner-u24 on 2026-12-08, at the lead's relay of the owner answers.

Design: `/mnt/data2/tmp-u24/delivery_routes/route_design_v2.md`, sha256 5dec0661971f9193dc379748e5c890d9dc4228b9d123e8c701478d6def1685d5, §0, §1, §3 and §4. Evidence:
- the history report, `/mnt/data2/tmp-u24/delivery-routes/history_report.md`, sha256 1c49e7ca…0840 (#1045 7506338152);
- the replay, S9 #1045 7506365996: `/mnt/data2/tmp-u24/delivery_routes/replay/`, script route_replay.py sha bfbff3368ae74826, rows `out_150_5_400/route_rows.json`, recompute.py sha b61b28faac9591d2 (retroactive note on #1045).

## Scope
1. **`tools/delivery/route_select.py`**, plus the data file **`tools/delivery/delivery_routes.yaml`**. The YAML holds the trigger globs, the caps (r1_src 150, r1_files 5, r3_src 400, re-route factor 2) and each route's phase list and test-selector route. Changing a cap or trigger is a data edit.
2. **Inputs, at push time,** from `git diff --numstat <base>...HEAD`, minus `tools/gate_checks/changed_files.EXCLUDED_PREFIXES`. Reuse that module; don't copy its list.
3. **Triggers (variant B).** The route is the max over all triggers:
   - R3:
     - `data/`, `config/` or `content/` paths;
     - `src/core/state.py` or migration paths;
     - `tests/fixtures/` or `codebase/baselines/`;
     - src lines > 400;
     - a diff hunk overlapping the AST span of a symbol named in a `docs/parity_ledger/*.yaml` `v2_evidence` (`path (`sym`)`). A citation with no symbol is NOT a trigger.
     - a file listed in a `registries/mechanisms.yaml` `implemented_by`;
     - test weakening: a removed `assert` line or test function, or an added `skip`/`xfail` in tests/.
   - R2:
     - src lines 151-400;
     - more than 5 src files;
     - more than one src layer (`src/<top>`; `src/domains/<x>` counts as its own layer);
     - `src/api/` or `.github/workflows/`;
     - a new top-level public def or class in a src file (AST, base vs head).
   - R1: any other non-doc change.
   - R0: only `docs/`, `agent-working/`, monitoring or handover paths.
   - docs/mechanics, docs/engine and docs/parity_ledger are NOT triggers: the close process requires them (replay: 183 of 199).
4. **Output.**
   - The route, plus one reason line per trigger with its path (e.g. `R3: parity-cited symbol resolve_move in src/engine/movement.py`). JSON (`--json`) and text.
   - The exact grep patterns for tests naming each changed module, derived from the module path (dotted import, `from` import, file path; never a bare stem), with the hits. testing-planner's selector is the test list; this is the reproducible cross-check.
   - Exit 0. `--expect R<n>` exits 3 when the computed route is heavier.
5. **The anti-quick-fix checks (design §3), reported for R1 and up:**
   - (a) the closing ticket's Approach has a non-empty `Covers:` line;
   - (b) the diff adds or changes a test function under tests/;
   - (c) that test has ≥2 distinct inputs: a parametrize with ≥2 cases, or ≥2 calls to a changed function with different literal args (AST).
   Each is reported as met, not met or not applicable. Whether the Covers class is the right generalisation, and whether the second input differs in kind, stays reviewer judgement; the output says so.
6. **Wiring, report-only:**
   - `tools/delivery/pr_render.py` adds a `Route: R<n> (script: <reasons>)` line to the PR body.
   - `tools/gate_checks/post_close_check.py` adds a report-only `route` line per PR, with the computed route and its reasons.
   - Nothing blocks.
7. **Replay fixture.** Commit a trimmed copy of the replay rows (PR number, paths, src lines, first CI outcome; no shas needed beyond what the test reads) under `tests/tools/fixtures/`. A test re-routes them and pins the per-route shares within a stated tolerance, so a trigger change shows its share shift in review. The pinned shares are test expectations: changing them later is an owner ask.

## Out of Scope
- `## Route`, `## Estimate` and `## Escape Of` ticket fields, the done_checker `route_consistent` condition, implement-ticket.js phase lists and re-routing against an estimate. Those belong to TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY.
- Any blocking (v3, a later owner call).
- The bookkeeping gate change: TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY.
- Test selection itself. testing-planner owns `tools/test_architecture/impact_report.py --route`; this script only names the route and prints the grep cross-check.
- CLAUDE.md, delivery_process.md and implement-ticket.js text. Each is its own owner ask with exact text, via lead-planner-u24.

## Acceptance Criteria
1. `route_select.py` computes R0-R3 from a diff using only the variant B triggers in `delivery_routes.yaml`. Tests:
   - each trigger in isolation;
   - max-wins;
   - the docs paths alone stay R0;
   - a file-only parity citation is not a trigger;
   - a hunk inside vs outside a cited symbol.
2. Re-routing the replay fixture reproduces variant B's shares (R0 17.0%, R1 52.3%, R2 11.9%, R3 18.7%, ±1 point each), or the difference is explained in the ticket. Variant B's figures come from the replay as R3 18.7% of the 923 PRs, which is 56% of the 245 src PRs. The mechanisms and test-weakening triggers were not in the replay, so their share shift is measured and reported.
3. The test-grep patterns are module-path-derived. A test shows that a bare-stem false hit (a file only mentioning `legality` as a word) is not matched.
4. The §3 checks report met, not met and not applicable correctly on fixture diffs.
5. pr_render shows the Route line; the post_close_check route line is report-only, and a test shows it never changes the exit code.
6. Run before the S10:
   - tests/tools for route_select, pr_render and post_close_check;
   - every `git grep -l` hit in tests/ for the changed modules;
   - ruff;
   - mypy.

## Related Tickets
- TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY (same owner answers, Q3)
- TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY (v2; waits for this ticket)
- TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB (post_close_check, where the route line goes)
- TCK-20261006-PATH-AND-PHASE-REPORT-AND-RETRO (path_report; keyed per route in v2)

## Related Docs
- docs/guides/delivery_process.md ("Tier Routing", "PR Lifecycle")
- docs/ai/ticket-lifecycle.md ("Tier Routing")

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY/. Design and evidence are on /mnt/data2, cited by sha above.

## Related Code Areas
- tools/delivery/ (new route_select.py and delivery_routes.yaml; pr_render.py)
- tools/gate_checks/post_close_check.py, tools/gate_checks/changed_files.py
- tests/tools/

## Assumptions / Open Questions
- The route data file lives at `tools/delivery/delivery_routes.yaml` (owned by agent-working via `tools/{delivery}/**`). `registries/delivery_routes.yaml` routes as unowned (`python -m tools.sessions.route`, 2026-12-08), so it is not used.
- The mechanisms trigger reads `registries/mechanisms.yaml` (rpg-planner's file) read-only.
- `--base` defaults to the merge base with origin/main. The owner's test rule (merge current main first) means the S10 names the merged head; the router runs there too.

## Durable state, lifecycle and clocks
N/A: delivery tooling only, with no src change and no durable simulation state.

## Problem
Delivery effort is the same for every change, while history shows risk follows diff size and paths, not ticket tier. Small changes pay for steps that catch nothing, and nothing names which route a change belongs to.

## Approach
A data-driven script computes the route from the pushed diff (variant B triggers, max-wins, escalate-only) and reports it on the PR and in the close check, report-only, with the replay rows as a regression fixture.

## Revert Path
Revert the PR. The Route line and the close-check route line disappear; nothing else reads them in v1.

## Implementation Notes
- AC2 difference, explained: the router gives R0 16.5 / R1 53.6 / R2 12.9 / R3 17.0 on the 923 rows (replay B: 17.0 / 52.3 / 11.9 / 18.7). The replay counted docs files named *migration* as R3 (16 PRs: 9 now R2, 7 R1), and top-level `*.md` as R0 (5 README.md PRs, R0 -> R1; this ticket's R0 list leaves them out). R3 among the 245 src PRs is 134 (55%, against the replay's 56%).
- Known gap: `path::symbol` parity citations do not change the route in v1 (info only).
- Known gap: the mechanisms `implemented_by` trigger is switched off in v1 (info only), so v1 matches the owner-approved shares (#1045 7506585716).
- Known gap: the close check runs the PR's own route_select code.
- Known gap: a test that builds a module path from parts is not found by the grep patterns.
- Known gap: the test-weakening trigger is switched off in v1 (`switches.r3_test_weakening`, info only; lead ruling #1045 7510371112), because the approved replay did not have it.
- This replaces Scope item 3's mechanisms and test-weakening entries under R3 until the owner decides on the measured shares.

## Test Summary
Result: passed; AC6 v5 at a9a193470 passed except one known path-length failure, and that file passed 138 of 138 on a short temp path at ebd7df600. Ruff (not a gate on tools/ or tests/) reports findings.
- AC6 v5 (S9 #1045 7510414835, amended 7516340183, 2026-12-08T13:24Z): registry in sync; ticket frontmatter and fields OK; 10 test files, 9 passed (route_select 72, post_close_check 95); mypy 0 new errors; health OK (3 new, 2 worse, report-only); packages 0; import contracts 17 kept; M0 72 passed, M1-M13 killed.
- The T7 failure is the long-temp-path one filed as TCK-20261207-PR-RENDER-T7-FAILS-ON-A-LONG-TMP-PATH: the output path was cut from the body line; the v5 basetemp is 3 characters longer than the v4 one, where the file passed 138. Rerun alone on a short basetemp at ebd7df600 (S9 #1045 7521688023, amended 7521711139): 138 passed, rc 0.
- Ruff on the four router files at ebd7df600 (S9 note #1045 7521776215): rc 1, 170 findings. route_select.py and post_close_check.py have none; pr_render.py has 37, none on new code (two too-many-arguments on existing signatures that gain one parameter); the new test file has 133 annotation and docstring findings. Lead ruling #1045 7521801857: no annotation pass, because blocking ruff covers src/ only.
- With the weakening switch off, R3 among the 245 src PRs is 134 (54.7%) and 157 of 923 (17.0%) overall: derived by grep from the ca4be3f84 per-PR rows, not a new run.
The bullets below are the earlier run at ca4be3f84, when test weakening still escalated.
- AC6 (S9 #1045 7506762886, 2026-12-08T05:18Z): 10 test files passed (pr_render 138, route_select 69, post_close_check 95, and 7 others); registry in sync; packages 0 problems; import contracts 17 kept. `mypy_gate` returned 0 with an empty output, so it did not meet the pass rule.
- Mutants M0-M12: all killed except M7 (bare-stem pattern), which SURVIVED: the grep first narrows candidates by module, path and from-package strings, so the AC3 test's bare-word file was never searched. Fixed by putting the bare word in a candidate file. The mutant script's `new=` count undercounts parametrized ids with spaces; KILLED is unaffected.
- Code health: OK; 3 new and 2 worse, all jscpd report-only, all in src/ files this branch does not touch.
- AC2 per-PR read (923 PRs, rc 0), R3 share of the 245 src PRs: baseline 54.7%; with mechanisms 65.3%, with `::` pairs 66.9%, with src constants 58.4%, all three 80.4%. The router as shipped gives 61.6% (23.3% of all PRs): the test-weakening trigger, which the replay did not have, moves 17 src PRs to R3. 166 PRs predate mechanisms.yaml, so its share covers later PRs only.

## Files Changed
- `tools/delivery/route_select.py` (new): the router.
- `tools/delivery/delivery_routes.yaml` (new): triggers, caps, the two switches and the route phases.
- `tools/delivery/pr_render.py`: the Route line in the PR body.
- `tools/gate_checks/post_close_check.py`: the report-only route line.
- `tests/tools/test_delivery_route_select.py` (new) and `tests/tools/fixtures/delivery_route_replay.jsonl` (new, 923 rows).
- `docs/REGISTRY.yaml` (regenerated), this ticket, its stored artifacts and the monitoring shard.

## Completion Summary
Router v1 computes R0-R3 from the diff and reports it on the PR body and in the close check; nothing blocks. The mechanisms and test-weakening triggers ship switched off and print as info reasons (lead rulings, #1045 7506585716 and 7510371112); the owner decides on the measured shares.

Docs search (`docs_search.py --start-sha cbe8613c4` at the merged head 79156969f, rc 0, 6 changed files, output close/docs_search_v2.out; an earlier run without a start sha searched nothing). `required`: none. Candidates, all path hits on `pr_render.py` or `post_close_check.py` by name: docs/guides/delivery_process.md (lines 158, 379, 412, 457, 493), docs/guides/cross_session_messages.md (118), docs/agent-monitoring/README.md (61), docs/plans/agent_infrastructure/session_layer_working_process.md, docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_AUDIT.md, docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md, docs/plans/codebase_health/import_linter_flip_batch_brief.md, and docs/plans/test_architecture/reference/rpg_gate_baseline_format.md (a symbol hit). Excluded as historical: docs/plans/agent_infrastructure/github_delivery_process/plan.md. No doc was edited here: the Route line text in delivery_process.md is a separate owner ask. Mechanism changed-code advisory: 0 drift findings.

Records on #1045: AC6 v5 7510414835 and 7516340183; T7 confirm 7521688023 and 7521711139 (138 passed); ruff and its ruling 7521776215 and 7521801857; ruff baseline (549 findings of the same family in two tests/tools files identical to main) and the close-round note 7521818859. The known gaps are listed under Implementation Notes.
