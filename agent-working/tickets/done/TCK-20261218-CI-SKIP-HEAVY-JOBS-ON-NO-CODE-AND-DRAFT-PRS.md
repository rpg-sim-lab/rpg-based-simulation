---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS

## Title
Tests workflow skips the heavy jobs on no-code PRs and on draft PRs

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 6; src 0; layers 1

## Request Summary
Lead finding of 12-18, which the owner OK'd as a speed-up under #1093 7836193209 (items 1 and 2 of the lead's CI list). Data from the last 7 days: 67 PRs merged, 45 of them with no game code; 191 Tests runs, about 2.9 per PR, 40 of them cancelled by a later push. One run takes about 9 min over about 24 contexts, even for a docs-only PR (#1164 ran unit and integration for a roadmap edit). `.github/workflows/test.yml` belongs to the testing domain (`tools/sessions/route.py`), so testing implements this. agent-working-planner-u24 scoped it.

## Scope
1. **No-code skip.** Extend the existing `Changed files (path-filter gate)` job with one more output, `run_code_lanes`. It is false only when EVERY changed path matches a no-code allowlist: `docs/**` except `docs/mechanics/`, `docs/engine/`, `docs/parity_ledger/` and `docs/world_rules/`; `agent-working/**`; `.claude/**`; `registries/{tag,layer}_registry.jsonl`; `*.md` at the repo root except `CLAUDE.md` (check whether any test pins CLAUDE.md before excluding it). Any other path sets it true, including `tools/`, `tests/`, `src/`, `data/`, `config/`, `content/`, `frontend/`, `codebase/`, `Makefile`, `pyproject.toml`, `uv.lock` and `.github/`. On a diff error the gate fails open (true), the same as today.
2. The unit (core/world, gameplay, infra/observability), integration, simulation-quality, scenario and migration jobs gain `needs.changes.outputs.run_code_lanes == 'true' ||` in their `if:`. Registry, static (Architecture / docs / static), Tools a-e / f-z, body-lint, Code health, Type check and close-check still run. A skipped job reports `skipped`.
3. **Drafts.** Add `ready_for_review` to `pull_request: types` (plus the defaults opened, synchronize, reopened). On a draft PR only the heavy sim lanes from step 2 skip (lead ruling 2026-12-18: owner 7678196033 has tooling tickets test on CI through draft PRs). Tools a-e / f-z, lint, static, Code health and Type check still run on drafts. Pushes to `main` and the nightly schedule are unchanged.
4. Document the new output beside the existing path-filter notes in test.yml, and add one line to `docs/testing/` where the other path filters are described.

### testing-planner additions (2026-12-18, before dispatch; inspected test.yml at main da4a22e3a)
5. **Doc-reading tests keep running.** `Unit · infra / observability` runs `tests/unit/docs` and `tests/unit/tools` (test.yml ~238-250), and those tests read `docs/` and `agent-working/` (for example test_doc_archive, test_route_scope, test_impact_report, test_marker_check). A no-code PR is exactly where they can go red. So on `run_code_lanes == 'false'`, unit-infra still runs, with only those two steps: step-level `if:` on the other steps. A docs-only PR then pays one short lane, not none.
6. **Other doc readers in skipped lanes.** Inventory every test file in a step-2 lane, other than those two dirs, that opens a path under the allowlist (a grep for `docs/` and `agent-working/` literals, excluding the four kept docs dirs; seen 12-18: tests/unit/observability/test_decision_trace_divergence_doc.py, tests/unit/strategic/test_scenario_runner.py, tests/unit/domains/adventure/test_delete_adventure_decision_phase_guards.py). Pin the list in a test.yml comment and run it in that same unit-infra no-code path. A guard test in `tests/architecture/` fails when a test file in a skippable lane names an allowlisted path and is not in that pinned list.
6a. **Scope 6 ruling (testing-planner 2026-12-18, on the implementer's finding).** A literal-regex inventory hits 135 test files in skippable lanes, most of them data references, so it is unusable. Instead:
   (a) `Agent orchestration / codex / replay` keeps running on no-code PRs. It tests process tooling, which reads `agent-working/`, and is not a sim lane. Record it in the job table as "runs on no-code; skips on draft: no".
   (b) For every other skippable lane, pin only tests that read an allowlisted path at runtime. Detection is an AST rule: a string literal (or an f-string or `/`-join whose head literal) starts with an allowlisted prefix and reaches `open`, `Path(...)`, `.read_text`/`.read_bytes`/`.open`, `glob`/`rglob`, `yaml.safe_load`/`json.load` of an opened file, or `os.path.join` in the same function. The guard in `tests/architecture/` uses the same detector, so the pinned list and the guard cannot disagree. Report the resulting count in the PR body. If it is still over ~30 files, stop and ask me before pinning.
   (c) Backstop: every push to main runs every lane (Scope 8). A red on main caused by a no-code PR is triaged like any main red. The docs line from step 4 states this. This is the accepted miss rate (owner #1045 7505730069: good enough and detectable).
7. **Job table.** Classify all 22 test.yml jobs, by exact `name:`, in a table in the PR body and in the docs line from step 4. For each job give: runs / skips on no-code / skips on draft. The jobs step 2 does not name must be decided explicitly: API / CLI / engine / logging, Agent orchestration / codex / replay, Perf / cert / arena, Backend image build, SimQ grade-anchor drift, Frontend (it already has its own filter, so keep that), Code health SARIF. Default for game-code lanes: skip on no-code and on draft.
8. **Event scoping.** The draft and no-code skips apply only when `github.event_name == 'pull_request'`. `push` to main, `schedule` and `workflow_dispatch` always run every lane. `workflow_dispatch` is how CI-only tooling tickets get tested on a feature branch (owner 12-14 CI-instead-of-host ruling), so a dispatch on a draft's branch must stay full.

## Out of Scope
- Branch protection. The required checks are only `Code health` and `Type check` (ruleset protect_branches, read 12-18). Both keep running, so nothing hangs on a skipped job. If the owner later makes a skipped job required, that job needs a reporting stub.
- The delivery_process.md rule (TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED) and the batching check (TCK-20261218-PR-BATCHING-REPORT-CHECK).
- The registry re-sync gate (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 removes the need for it).

## Acceptance Criteria
1. On a PR that changes only `docs/guides/` and `agent-working/` files, the step-2 jobs report skipped, and Code health, Type check, static and close-check run.
2. On a PR that changes one `tools/` or `src/` file, every lane runs as today.
3. On a draft PR the step-2 sim lanes are skipped, Tools a-e / f-z run, and marking it ready starts one full run.
4. A diff failure in the gate still runs everything (fail-open).
4a. On the AC1 docs-only PR, unit-infra runs only its docs, tools and pinned doc-reader steps, and they pass. The architecture guard from Scope 6 has a red unit case: a temp test in a skipped lane naming `docs/guides/x.md` and not pinned.
4b. A `workflow_dispatch` run on a draft PR's branch runs every lane (one run id in the PR body). The allowlist regex has a unit test with at least the paths named in Scope (see `tests/tools/` for the existing path-filter regex tests, if any).
5. Measured after a week: runs per PR and minutes per no-code PR, compared with the 2.9 / ~9 min baseline above. This is report-only, and the lead reads it.

## Related Tickets
TCK-20260819-CI-NARROW-PATH-FILTERED-JOBS (the gate this extends), TCK-20260906-CI-FRONTEND-PATH-FILTER, TCK-20261005-CI-SKIP-HEAVY-JOBS-ON-REGISTRY-ONLY-RESYNC.

## Related Docs
docs/testing/migration_ci_lanes.md ("Path-Based Skip Condition"), docs/guides/delivery_process.md.

## Related Stored Artifacts
None yet.

## Related Code Areas
.github/workflows/test.yml (`changes` job and lane `if:` lines).

## Assumptions / Open Questions
- testing-planner 2026-12-18: drift pair. rpg-measure-stage.yml copies rpg-gate-report.yml's setup, not test.yml's, so it is not touched. If test.yml's setup steps change, tell rpg-planner anyway.
- Tooling PRs are opened as drafts so CI can test them before review (owner #1093 7678196033). With drafts skipped, a tooling PR gets its tests only when it is marked ready. The planner marks it ready after review, and a red run means one fix push. The lead accepted this trade in the CI list.

## Durable state, lifecycle and clocks
None. This is CI config only.

## Problem
Every PR runs every lane on every push, docs-only and draft PRs included (`.github/workflows/test.yml:25`, no skip before this ticket). That is about 9 min and about 24 contexts per run, about 2.9 runs per PR.

## Approach
One more output on the existing fail-open path-filter gate, and a draft condition on the heavy lanes.

## Revert Path
Revert the test.yml commit. Every lane then runs on every push again.

## Implementation Notes
- Pin list lives in tools/test_architecture/ci_doc_reader_pins.txt (not a test.yml comment) so the guard can read it; test.yml comments point to it.
- Detector result: 16 pinned files (under the ~30 stop line), 56 skippable test roots read from test.yml itself.
- Draft skips key on `run_code_lanes`; Agent orchestration ignores it (6a).

## Test Summary
- Unit: tests/tools/test_ci_no_code_skip.py, tests/architecture/test_ci_no_code_doc_reader_pins.py, tests/tools/test_delivery_ci_lanes.py, the two narrowed static guards: green in CI on #1167 head da21266be (pull_request runs 50302735619, 50302735555, 50302735799).
- `gh workflow run test.yml --ref testing-ci-skip-no-code-and-draft`: run 50304936831 success (20 passed, 2 skipped by design), the full dispatch on a draft's branch (AC4b).
- Draft path: the draft PR run skipped the sim lanes and ran Tools, static, health, type and agent orchestration.

## Files Changed
.github/workflows/test.yml; tools/test_architecture/ci_no_code_skip.py and ci_doc_reader_pins.txt; tools/delivery/ci_lanes.py; docs/testing/migration_ci_lanes.md; tests/architecture/test_ci_no_code_doc_reader_pins.py; tests/tools/test_ci_no_code_skip.py; tests/tools/test_delivery_ci_lanes.py; tests/static/test_ci_narrow_path_filtered_jobs.py and test_ci_step_summary_reporting.py (narrowed, one clause each); docs/REGISTRY.yaml.

## Completion Summary
Heavy sim lanes skip on no-code diffs and draft PRs (pull_request only); push, schedule and dispatch run everything; marking ready starts a full run. 16 doc-reading tests are pinned into unit-infra. ci_lanes.py reads draft-dependent lanes as unknown.

S12 run-data cleanup: owner approval #1093 comment 7842434216 (2026-12-18). Removed 205 run dirs (366M) from .claude/worktrees/testing/data/runs via `done_checker_static.py --clean-data-runs --path <id>`, none by rm -rf. Ids:
- generic_42_2_3237367_4f6220b7
- generic_42_2_3237367_66ffa11d
- generic_42_2_3237367_cdb59a52
- generic_42_2_3237367_e87f6129
- generic_42_2_3331879_0d6ec073
- generic_42_2_3331879_437915e1
- generic_42_2_3331879_7bd8139b
- generic_42_2_3331879_fb1f9176
- run_1792778968_5169_2029581_da77d464
- run_1792779084_5169_2030783_72b4a2e8
- run_1792779085_5169_2030783_b7490f41
- run_1792981394_5169_3345707_795a2f58
- run_1792981394_5256_3345707_05ec7b63
- run_1792981395_5256_3345707_8df1af1b
- run_1792981396_5256_3345707_2a7c2b88
- run_1792981396_5256_3345707_6670fd34
- run_1792981397_5256_3345707_6f7d4229
- run_1792981397_5256_3345707_6fcce1d7
- run_1792981397_5256_3345707_75146a98
- run_1792981397_5256_3345707_abe9ae0b
- run_1792981398_5169_3345707_42d34b64
- run_1792981398_5169_3345707_f4564cb2
- run_1792981399_5169_3345707_710b9c9e
- run_1792981401_8937_3345707_16092616
- run_1792981401_8937_3345707_beb4f0f6
- run_1792981401_8937_3345707_f2423fac
- run_1792981402_8937_3345707_0d0eb139
- run_1792981402_8937_3345707_0d38c373
- run_1792981402_8937_3345707_6ca45c61
- run_1792981402_8937_3345707_867aaa9e
- run_1792981403_8937_3345707_165a65ed
- run_1792981403_8937_3345707_b996f33f
- run_1792981403_8937_3345707_cc7f684d
- run_1792981409_5169_3345707_ec6f590d
- run_1792981411_5169_3345707_7e166edd
- run_1794803728_1855_1208411_970d897f
- run_1794803728_1855_1208411_d13a7053
- run_1794803729_1855_1208411_e4981d12
- run_1794803738_1855_1208578_3b6c188e
- run_1794803738_1855_1208578_790bad21
- run_1794803739_1855_1208578_77b1ab41
- run_1794803742_1855_1208758_0020b27f
- run_1794803743_1855_1208758_bab2262a
- run_1794803744_1855_1208758_9b4a8b70
- run_1794803745_1855_1208758_4a6760e7
- run_1794803745_1855_1208758_e60ef2ad
- run_1794803746_1855_1208758_b166fd8e
- run_1794803747_1855_1208758_0d546eac
- run_1794803747_1855_1208758_a0095323
- run_1794803748_1855_1208758_300144b5
- run_1794803748_1855_1208758_ba10666d
- run_1794803749_1855_1208758_467141eb
- run_1794803750_1855_1208758_9087d816
- run_1794803750_1855_1208758_ed381ecb
- run_1794803750_1855_1208758_fb05641d
- run_1794803751_1855_1208758_c1b08fce
- run_1794803751_1855_1208758_f1fd2703
- run_1794803751_1855_1208758_f41a74e3
- run_1794803752_1855_1208758_3d4f2cae
- run_1794803752_1855_1208758_a8a5eac1
- run_1794803752_1855_1208758_c5f1982c
- run_1794803752_1855_1208758_d3945816
- run_1794803753_1855_1208758_45fad714
- run_1794803753_1855_1208758_9b682f9a
- run_1794803753_1855_1208758_dbce2f03
- run_1794803753_1855_1208758_ef60ef8b
- run_1794803754_1855_1208758_3d4f8f26
- run_1794803754_1855_1208758_40e27e60
- run_1794803754_1855_1208758_6323d3a4
- run_1794803754_1855_1208758_87e94419
- run_1794803755_1855_1208758_396f5dc0
- run_1794803755_1855_1208758_3d59289b
- run_1794803756_1855_1208758_caee3c26
- run_1794803756_1855_1208758_f549e514
- run_1794803757_1855_1208758_526f8fd7
- run_1794803757_1855_1208758_5d4fe906
- run_1794803758_1855_1208758_2c2577fa
- run_1794803758_1855_1208758_59ba71e7
- run_1794803761_1855_1208758_57d64d2a
- run_1794803762_1855_1208758_968da430
- run_1794803763_1855_1208758_c59b04a8
- run_1794803763_1855_1208758_da081a98
- run_1794803763_1855_1208758_f4740526
- run_1794803763_1855_1208758_f5b2969a
- run_1794803764_1855_1208758_53d934f3
- run_1794803764_1855_1208758_5f474244
- run_1794803764_1855_1208758_67cc6bdd
- run_1794803764_1855_1208758_ec4fca72
- run_1794803771_1855_1208758_911dfd55
- run_1794803777_1855_1208758_950bb9bc
- run_1794803779_1855_1208758_1a7ad573
- run_1794803780_1855_1208758_4f1007e0
- run_1794803799_1855_1209861_9d8dc84a
- run_1794803802_1855_1210121_929b5e77
- run_1794803824_5169_1210513_2be58b49
- run_1794803826_5169_1210517_1f3a95aa
- run_1794803828_5169_1210530_d49cf94d
- run_1794803831_5169_1210608_febb8403
- run_1794803833_5169_1210673_c89c7519
- run_1794803835_5169_1210757_541977ac
- run_1794803839_5169_1210897_1fd3a57a
- run_1794803839_5169_1210897_5a3d3ffe
- run_1794803839_5169_1210897_673782aa
- run_1794803839_5169_1210897_d4b8e46f
- run_1794803840_5169_1210897_6a2990b4
- run_1794803840_5169_1210897_766b6cfa
- run_1794803840_5169_1210897_d4d04582
- run_1794803842_5169_1210897_16baee83
- run_1794803843_5169_1210897_47795d81
- run_1794803907_1855_1210135_3c50dedc
- run_1794804049_1855_1218331_e8263265
- run_1794804050_1855_1218331_58da08b7
- run_1794804050_1855_1218331_71831484
- run_1794804062_1855_1218331_08f797fa
- run_1794805331_5173_1246820_ded02ad0
- run_1794805450_5173_1250882_48aef436
- run_1794806050_6220_1250882_c4ff201d
- run_1794806650_3344_1250882_c2e79d26
- run_1794807157_3344_1250882_121eb6d5
- run_1794807250_5169_1250882_65456005
- run_1794807261_5169_1250882_91972b0b
- run_1794807271_5169_1250882_b017bc3f
- run_1794807281_5169_1250882_b2eed568
- run_1794807291_5169_1250882_e9bf631e
- run_1794807302_5169_1250882_bac3c8a7
- run_1794807312_5169_1250882_7a1dc1d1
- run_1794807312_5169_1250882_db9315e7
- run_1794807313_5169_1250882_16e69434
- run_1794807313_5169_1250882_43105d54
- run_1794807313_5169_1250882_ce560efa
- run_1794807325_5169_1250882_bae28360
- run_1794807335_5169_1250882_444f78ca
- run_1794807345_5169_1250882_72affffc
- run_1794807355_5169_1250882_80ac06dd
- run_1794807366_5169_1250882_2cc33137
- run_1794807376_5169_1250882_810981ce
- run_1794807376_5169_1250882_9cba02f6
- run_1794807376_5169_1250882_ac66911a
- run_1794807377_5169_1250882_24544892
- run_1794807462_5169_1276176_06e68da7
- run_1794807472_5169_1276176_2494025e
- run_1794807483_5169_1276176_c85b7d02
- run_1794807493_5169_1276176_e636386d
- run_1794807503_5169_1276176_07dfe258
- run_1794807513_5169_1276176_a3bacbdb
- run_1794807524_5169_1276176_61905240
- run_1794807524_5169_1276176_844d071f
- run_1794807524_5169_1276176_e7075535
- run_1794807533_5169_1276976_87fb0024
- run_1794807533_5169_1276976_9964e9d0
- run_1794807533_5169_1276976_a56466b0
- run_1794807535_5169_1277023_af193cfb
- run_1794807545_5169_1277023_ea4e3591
- run_1794807556_5169_1277023_53aa9963
- run_1794807566_5169_1277023_5340c9a0
- run_1794807576_5169_1277023_be79252e
- run_1794807586_5169_1277023_4987c83e
- run_1794807597_5169_1277023_bbb835ef
- run_1794807660_5169_1278620_5242404a
- run_1794807670_5169_1278620_44276dc4
- run_1794807680_5169_1278620_8ef4c9ce
- run_1794807691_5169_1278620_ed8fd380
- run_1794807701_5169_1278620_bcd91dd9
- run_1794807720_5169_1279569_ae5bb5b1
- run_1794807721_5169_1279569_639baca7
- run_1794807723_5169_1279569_8c4cb675
- run_1794807734_5169_1279828_938488e1
- run_1794807745_5169_1279828_0a3e6646
- run_1794807755_5169_1279828_35eda249
- run_1794807765_5169_1279828_45f5262a
- run_1794807776_5169_1279828_5286e529
- run_1794807786_5169_1279828_481b70ad
- run_1794807796_5169_1279828_95cb5a1d
- run_1794807806_5169_1279828_414f0048
- run_1794807817_5169_1279828_8703e4e9
- run_1794807827_5169_1279828_64a00990
- run_1794807828_5169_1279828_3854e35e
- run_1794807829_5169_1279828_d992e5f1
- run_1794807839_5169_1281284_1408b881
- run_1794807841_5169_1281284_8df3c9c8
- run_1794807842_5169_1281284_b51b9925
- run_1794807843_5169_1281284_8ae02787
- run_1794807845_5169_1281284_95943d11
- run_1794807846_5169_1281284_435dee52
- run_1794807847_5169_1281284_48c8c75a
- run_1794807848_5169_1281284_06f204e3
- run_1794807850_5169_1281284_0fc14c0b
- run_1794807858_5169_1282777_d465948e
- run_1794807860_5169_1282777_c2b0160c
- run_1794807861_5169_1282777_7dbba9c0
- run_1794807862_5169_1282777_0f39247a
- run_1794807863_5169_1282777_a4f58a7c
- run_1794807865_5169_1282777_0985ade5
- run_1794807866_5169_1282777_2ecfda42
- run_1794807866_5169_1282777_b501f0ff
- run_1794807866_5169_1282777_c1139942
- run_1794807870_5169_1282863_82d26b29
- run_1794807871_5169_1282863_8a583426
- run_1794807873_5169_1282863_e106a42d
- run_1794807874_5169_1282863_e581ea1b
- run_1794807875_5169_1282863_5cc6da97
- run_1794807876_5169_1282863_71d12386
- run_1794807878_5169_1282863_7fe04fe6
- run_1794807879_5169_1282863_a19bc08b
- run_1794807880_5169_1282863_41678c8b
