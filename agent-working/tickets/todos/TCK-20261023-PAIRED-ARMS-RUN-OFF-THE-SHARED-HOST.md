---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261023-PAIRED-ARMS-RUN-OFF-THE-SHARED-HOST
phase: open
date: 2026-10-23
tags: [testing, performance, determinism]
---

# TCK-20261023-PAIRED-ARMS-RUN-OFF-THE-SHARED-HOST

## Title
Paired arms can run on GitHub-hosted runners through a testing-owned workflow_dispatch workflow, and their results are compared by the existing paired.py

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Draft T2 of `docs/plans/architecture/faster_feature_testing_draft_tickets.md` (#719, #724), filed by testing-planner with the split agreed with rpg-planner on 2026-10-23.

`tools/rpg_measure/paired.py` defaults to `--jobs 2` ("the reaper kills at 3 heavy processes"). The shared u24 host has 6 cores and 8.7 GB, swap is full and there was a global OOM on 2026-10-22, so a 5-seed step takes about 2-3 h and blocks other work. The gate already shards per world on CI (`rpg-gate-report.yml`), but paired arms have no CI path.

Platform's runner facts (#593 issuecomment-6345851046):
- no self-hosted runner exists;
- GitHub-hosted is 4 vCPU / 16 GB with a 6 h job limit, and free on a public repo;
- the CPU model varies, so runner identity is a description and not a pinned machine;
- both arms of a pair should run in the same job on one VM.

**Split (rpg-planner, 2026-10-23):**
- testing owns the workflow;
- rpg WRITES the `paired.py` "compare collected results" option and testing reviews it (rpg child ticket);
- `arm_child.py` is unchanged.

## Scope
1. `.github/workflows/paired-arms.yml` (testing-owned).
   - Trigger: `workflow_dispatch` only. Inputs: `base_sha`, `new_sha`, `step`, `worlds`, `seeds`, `ticks` and `self_check` (seed42 | full | off).
   - Concurrency `paired-arms-${{ inputs.step }}`, `cancel-in-progress: false`.
   - Pinned actions by SHA, per the pin guard.
2. A matrix over (world, seed). Each job:
   - checks out both SHAs into separate trees;
   - runs BOTH arms on that VM through the unchanged `arm_child.py`, with `PYTHONHASHSEED=0` and the same cache key `<sha>-<child hash>-<ticks>`;
   - writes the arm documents plus a runner-identity record: `runner.name`, image name and version, CPU model, nproc, MemTotal, Python version, OS. This is recorded once per job;
     (changed 2026-10-26 at rpg-planner's request, accepted by testing-planner: the record is written beside EACH result as `<world>_<seed>.cost.json` `runner`, per the contract of rpg's TCK-20261026-PAIRED-COMPARES-COLLECTED-OFF-HOST-RESULTS, because the merged layout has no per-job directory and the repeat arm is its own result);
   - uploads `paired-arms-<step>-<world>-s<seed>`.

   The base-vs-base self-check runs the same way, as its own matrix entries.
3. An aggregate job downloads every arm artifact and runs `paired.py`'s collected-results option (rpg's). It writes the step's verdict to the step summary and uploads it. That option must still apply `require_host_independent_runs` / `--legacy-base` and the STOP rule unchanged (rpg's condition).
4. **Identity rule (PERF-D2 / DET-PORT-0):**
   - base and new arms of one (world, seed) always come from the same job;
   - the aggregate refuses to compare arms whose runner-identity records differ in Python version or OS;
   - an off-host result is never compared with a local result, except in AC1's one-time equality proof.
5. Every arm run's `wall_seconds` and `peak_rss_mb` go into the job's result. If TCK-20261023-MEASURED-STEP-RUN-AND-RERUN-LEDGER is on main, a ledger row goes in the aggregate artifact too.
6. The workflow is never a required check (roadmap principle 8), and it never runs on `pull_request` or `push`.

## Out of Scope
- Changing what paired runs measure or prove, the STOP rule or the stats.
- A self-hosted runner (a platform ticket plus an owner decision on hardware).
- Writing the paired.py option (rpg).
- Running the gate through this workflow (the gate already has rpg-gate-report.yml).

## Acceptance Criteria
- [x] AC1 (met 2026-11-16, see Test Summary): on one real step (rpg names it), the off-host verdict document equals the local one byte for byte, apart from the runner-identity and wall-time fields, which are listed explicitly. The comparison command and both outputs go in Test Summary.
- [x] AC2: the runner identity is recorded with the results, and the aggregate refuses a mixed Python version or OS, with a test on fake artifacts.
- [ ] AC3: per-arm wall time and peak RSS are in the results (T1).
- [x] AC4: the workflow is pinned (the pin guard passes), it is `workflow_dispatch`-only, and a static test asserts that it has no `pull_request` / `push` trigger and that its concurrency does not cancel.
- [x] AC5: rpg's collected-results option (its own PR) is reviewed by testing-planner, and the STOP and host-independence refusals are tested there.
- Added 2026-11-15 (testing-planner), from rpg-designer's runner-evidence rule (#634, items a-f accepted plus g-j; relayed by lead-planner-u24). These ACs are built only after the owner's go on a proposal with cost (#715 6891576449 item 3):
- [x] AC6 (g) (done in TCK-20261115-PAIRED-ARMS-EVIDENCE-SETS-NEED-THEIR-REPEAT-AND-ONE-LOCKED-ENVIRONMENT): an evidence set must include self-checks. `plan --self-check off` is refused for an evidence dispatch, and the base-vs-base repeat runs on the runner (tested).
- [x] AC7 (h) (done in TCK-20261115-PAIRED-ARMS-EVIDENCE-SETS-NEED-THEIR-REPEAT-AND-ONE-LOCKED-ENVIRONMENT): the runner identity carries the sha256 of the tool checkout's `uv.lock`, and assembly refuses a set whose jobs differ in it (tested on fake artifacts).
- [x] AC8 (i) (done in TCK-20261115-PAIRED-ARMS-EVIDENCE-SETS-NEED-THEIR-REPEAT-AND-ONE-LOCKED-ENVIRONMENT): the paired cache key becomes `<sha12>-<child hash8>-<ticks>-<env8>[-repeat]`, as ruled by rpg-planner (lead relay, 2026-11-15).
  - env8 is the first 8 hex characters of the sha256 of the canonical JSON {runner: "local:<host>" | "ci:<label>", python: major.minor.micro, os: system + release, uv_lock: the sha256 of the tool checkout's uv.lock (falling back to the arm tree's, recorded as which one)}.
  - Each result dir gets an env.json holding that object, and `--collected` refuses a mismatch.
  - Old-format entries are a miss and are never deleted.
  - Tests: a local and a CI env give different keys; the same env gives the same key; a uv.lock change gives a new key; an old entry is a miss; a mismatched env.json is refused.
  - paired.py is rpg's file, under rpg-planner's ruling.
- [ ] AC9 (j) HELD: built as a T2 follow-on on the spy hook of TCK-20261115-PAIRED-PASS-RECORDS-THE-HOLD-LINE-AND-CHECKS-ITS-BASE after that lands; no second hook (rpg-planner and lead-planner-u24, 2026-11-15; testing-planner relay; owner scope 6893752032). The plain-twin control (rpg-designer, #634):
  - A spied arm cell is compared with its plain twin: the same tree, world, seed, ticks and flags, through the same arm-child entry, in the same job. It passes if the full final_hash is equal and the spied run has 0 exceptions.
  - The fix arm has at least 3 controls (1 per world, rotated seeds, recorded). The base arm has 1 control per cache build.
  - A controlled job runs 3 arm children on one VM.
  - A failed control voids the set, with no retry (tested).
- [ ] AC10: the AC1 comparison uses one fixed post-fix tool commit for both the local step (ubuntu's heavy slot) and the CI dispatch. Its DET-PORT tier is stated as DET-PORT-2 (testing-planner ruling, 2026-11-15). Equality is evidence for that step only, not a portability claim.

## Related Tickets
- TCK-20261023-MEASURED-STEP-RUN-AND-RERUN-LEDGER (T1)
- the rpg child ticket for the paired.py collected-results option (rpg-planner files it)
- T3, `no_replay` for paired arms (rpg files it and implements it; testing-planner reviews). The gate stays in Mode 1 until T3's proof passes.

## Related Docs
- docs/plans/architecture/faster_feature_testing_draft_tickets.md (T2)
- docs/plans/architecture/engine_execution_modes_proposal.md §6 (T2 runner facts)
- docs/plans/architecture/conformance_suite_design.md §8

## Related Stored Artifacts
- none

## Related Code Areas
- .github/workflows/paired-arms.yml (new)
- tools/rpg_measure/paired.py, arm_child.py (rpg; read-only here)

## Assumptions / Open Questions
- The GitHub Actions minutes cost for a 5-seed step is unmeasured. AC1's run measures it. If one step needs more than 3 runner-hours, tell the owner before the second use.

## Implementation Notes
Testing half built 2026-10-26; see the staging investigation.md / plan.md. Contract with rpg-planner for `paired.py --collected` is recorded there (cost.json per result with the runner record; `--verdict-json`; exit 0/1/2; one extra `- runners:` line). Choices beyond the ticket text: runner identity lives in each result's cost.json (rpg's request), not a per-job file; a boolean `legacy_base` input passes `--legacy-base`; `--neutral`, `--report-only`, `--legacy-new`, `--div` are not offered; the plan job imports paired.py's WORLDS and TERRAIN_WORLD (no copy, per testing-planner). The aggregate calls rpg's option and fails with a clear message until it is on main. The T1 ledger row waits for T1 on main.

- 2026-11-15, ACs 6-8 built (owner 6893752032 (A), build only, no runs; testing-planner dispatch):
  - AC6: `paired_arms plan --evidence` (and `plan_matrix(evidence=True)`) refuses `--self-check off`; the workflow gets an `evidence` boolean input, default true, passed to the plan step. The base-vs-base repeat already runs on the runner as the `-self` job. Choice beyond the ticket text: "evidence dispatch" is the `evidence` input (default true), so a non-evidence exploratory run must opt out.
  - AC7: `runner_identity` adds `uv_lock` (sha256 of the TOOL checkout's uv.lock; "missing" if absent); it is a required identity field, and assembly refuses jobs, and the arms of a key, that differ in it.
  - AC8: `paired.py` key = ordered components `key_components` (sha12, child8, ticks, env8) joined by `result_key`, then `-repeat`; a later spy component is added in `key_components` only. env8 = first 8 hex of sha256 of the canonical JSON of `run_env()` ({runner `local:<host>`|`ci:<ImageOS>-<ImageVersion>`, python micro, os system+release, uv_lock, uv_lock_source tool|arm_tree|none}). `env.json` is written in each result dir by `run_one` and `paired_arms.run_arm`. `--collected` finds the dir by prefix (the aggregate's own env is not needed) and `env_problems` refuses: no env.json, env.json not hashing to the dir's env8, several dirs for one arm, or arms built under different env8. Old-format dirs are never read (a miss) and never deleted. The uv.lock arm-tree fallback exists in `uv_lock_digest(arm_tree=)` but the local and CI flows always have the tool checkout's lock.
  - AC9 added no spy argument, env read or hook to arm_child or paired.py.

- 2026-11-16, AC1 met (testing-planner dispatch; owner #715 6896604049 for the local step, 6910999832 for the CI dispatch). The step: `paired.py --base 4eaab4d8b0a01d33afc2f2c5e322168d60300c06 --new 5e58ae8571db8542c5b45f754762a231dcebcaee --step nonflight-move-off-engagement --div 2.204 --seeds 42 43 --jobs 1` (default ticks 5000, three worlds, self-check seed42), local tool checkout f94417e6f, 2h09m44s on the shared host. CI: paired-arms run 43829429355 on main db6b4579d, all 9 arms plus Aggregate and compare green. AC10 as amended by the owner: the CI tool commit db6b4579d may differ from the local f94417e6f by #928, #930 and #937 (path, key and log changes), with `arm_child.py` unchanged and `child_hash()` 9d13c131. It is evidence for this step only (DET-PORT-2), not a portability claim.

## Test Summary
- tests/static/test_ci_paired_arms_workflow_shape.py (new, 10) and tests/unit/tools/test_paired_arms.py (new, ~30, fake artifacts): pass, with the rest of tests/static (196 passed together with the workflow-support tests). AC2 refusals (mixed Python or OS) tested on fake artifacts; AC4 static test and the pin and context guards cover the workflow.
- AC1 (off-host table equals the local one except the `- runners:` line) and AC3's ledger row are pending: they need a dispatch on main after rpg's `--collected` and T1. No heavy run was done locally.
- 2026-10-28, after rpg's `--collected` (#752) and T1 (#773) reached main: checked T2 against the merged reader (results/<sha12>-<child hash>-<ticks>[-repeat]/, cost.json `wall_seconds`, `peak_rss_mb`, `runner`{name, image, cpu_model, nproc, mem_total_mb, python, os}); they match. Added `test_jobs_run_by_run_arm_and_assembled_are_accepted_by_paireds_real_collected_compare`: every planned job (3 worlds x seeds 42,43 plus the seed-42 self jobs) is written by `run_arm` into its own cache with only the child faked, assembled, and compared by the real `paired.main(["--collected", ...])`: exit 0, self-check spread 0 over 3 runs, exactly one `- runners` line, nothing executed. Mutation check: writing the cost file as `.costs.json` makes it fail. tests/unit/tools/test_paired_arms.py: 25 passed.

- 2026-11-15, ACs 6-8: tests/unit/tools/test_paired_arms.py (AC6 x2, AC7 x2 + the uv_lock refusal case), tests/unit/tools/test_paired_env_key.py (new, 9: local vs CI, same env, uv.lock change, ordered components, old entry a miss and kept, collected found by its own env8, mismatched env.json, missing env.json and two environments, run_arm writes env.json), tests/static/test_ci_paired_arms_workflow_shape.py (+1). 85 passed across test_paired_env_key, test_rpg_measure, test_rpg_measure_collected, test_paired_arms; 16 static; run_ledger 76. No run of any kind.

- 2026-11-16, AC1 evidence (the CI log was read with `gh run view 43829429355 --log --job 133182161286`, since artifacts cannot be downloaded from this host; the table and verdict were taken from the workflow's print step, with only the gh log prefix stripped):
  - `verdict.json`: byte-identical, sha256 727779b37ddf1242bbd5a0528f2db874c4822c8a484db0a13b3e303907fbc673 on both sides: `{"detail": null, "mode": "step", "outcome": "PASS"}`.
  - `table.md`: identical except for one trailing newline. After removing only the `- runners (collected off host): ...` line, the CI file's sha256 is 70149fd9355ecfab853f33e84864698b2ade49cb85d45e40e93cf12bb1a1e3cf, and that content plus one "\n" is the local table's 9dee6368f6e4c5fddff056eb08171173761eaff1f3fb7a1386db0412274f488b. The extra newline is a capture artifact: the local table was captured from stdout (`print(text)` adds a newline), the CI one from `--out`.
  - Beyond the ticket: all 18 `final_hash` and `start_hash` values printed by the CI `run-arm` lines equal the local arm documents (18 of 18). The base-vs-base self-check is spread 0 (3 runs) in both tables, and in the arm logs each self job's base and repeat final hashes match.
  - Image versions in the set: ['20261111.196.1'], a single patch. The assemble line says "cross-patch identity not exercised in this set", so identity ACROSS image patches is still UNPROVEN.
  - Cost: about 2.4 runner-hours for the 9 arm jobs (arm compute 8386 s = 2.33 h from the `run-arm` wall times, plus job set-up), under the 3 runner-hour flag in Assumptions. Per arm 4.5 to 12 minutes. The local run took 2h09m44s wall on the shared host. Peak RSS was not recorded locally; the CI cost.json carries it.
  - The evidence files are in `.claude/worktrees/testing-ac1-out/` (local) and `.../ci-43829429355/` (CI), kept until the owner's delete go.
- 2026-11-16, portability evidence (not a gate; DET-PORT-2 unchanged, each host still measures against its own base): u24's and ubuntu's M1-base at 9c398a068, on different hosts, venvs and env8, produced identical s42 start/final hashes on all 3 gate worlds: frontier_living_world 0ce50903/07b42d12, urban_political 71587453/e2f7e779, crowded_frontier 74732d0d/e3ed046d (#715 6921350576). Together with AC1 (CI = local, 18/18), that is three environments agreeing; cross-image-patch identity on CI is still not exercised.

## Files Changed
- .github/workflows/paired-arms.yml (new)
- tools/test_architecture/paired_arms.py (new)
- docs/plans/test_architecture/reference/paired_arms_off_host.md (new)
- tests/static/test_ci_paired_arms_workflow_shape.py (new)
- tests/unit/tools/test_paired_arms.py (new; + the real --collected round-trip test)
- docs/plans/test_architecture/reference/run_ledger.md (T1 review nit, lead-planner-u24 on #773: an invocation writes a started row and an end row, not one row)
- ACs 6-8: tools/test_architecture/paired_arms.py, tools/rpg_measure/paired.py (rpg's file, under rpg-planner's env8 ruling), .github/workflows/paired-arms.yml, tests/unit/tools/test_paired_env_key.py (new) and the tests above
- tests/static/test_workflow_actions_pinned_by_sha.py, tests/static/test_workflow_run_blocks_take_github_context_via_env.py (cover the new workflow)

## Completion Summary
Back to todos on 2026-12-29 (testing-planner). The workflow is on main and was proven on 2026-11-16; it has not been started since. Nobody works on what is left, and nothing waits for it:
- AC3: wall time and peak memory are in each result. The missing ledger row will not come: TCK-20261023-PAIRED-WRITES-ONE-RUN-LEDGER-ROW-PER-INVOCATION was closed WONT-DO with the owner's approval (#1093 8067514804).
- AC9 (the plain-twin control): the ticket it waited for, TCK-20261115-PAIRED-PASS-RECORDS-THE-HOLD-LINE-AND-CHECKS-ITS-BASE, is done, so it could be built. It is not worth building now: a PR no longer needs before-and-after runs (#1093 8024911069 a).
- AC10: the comparison ran on 2026-11-16 as amended by the owner (see Implementation Notes).
Pick it up again only if paired runs come back as evidence. Otherwise close it at the next to-do review.

Earlier status:
Still OPEN (AC9 HELD; AC3's ledger row pending). Status 2026-10-31 under owner go #715 6543261623. T2 merged in #775; rpg's option in #752; T1 in #773.
- AC1 MET 2026-11-16: run 43829429355 (see Test Summary): verdict byte-identical, table identical but for one capture newline, 18 of 18 hashes equal the local ones. Cross-patch identity remains unproven.
- AC2, AC4: met.
- AC3 OPEN on its ledger row only: wall_seconds and peak_rss_mb are in each cost.json. The row depends on TCK-20261023-PAIRED-WRITES-ONE-RUN-LEDGER-ROW-PER-INVOCATION (rpg, in todos).
- AC5 met late: #752 merged without my review (only a lead cross-domain comment). I reviewed it after the merge on 2026-10-31: the collected branch of tools/rpg_measure/paired.py and the refusal tests in tests/unit/tools/test_rpg_measure_collected.py (18 passed). A differing python, os or image is refused, a differing repeat runner is refused, a missing result is refused with nothing run, a non-identical repeat is refused, and neutral STOP exits 1. Non-blocking finding: a key with no cost.json has no runner, so `runner_identity` has nothing to compare and the host-independence refusal cannot fire for it. That is the agreed contract (a missing cost.json is not a refusal), and paired_arms.py always writes one, so it matters only for hand-assembled caches. AC1 must confirm the `- runners:` line is present. These refusals are proven on fake artifacts, not on a real off-host run; that is AC1.

