---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT
phase: done
date: 2026-12-18
tags: [testing, architecture]
---

# TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT

## Title
A standard behaviour kit runs base against head in one command with one report

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 10; src 0; layers 1

## Request Summary
Owner #1093 7836193209 (delivery speed-ups; a frozen-list exception) asks for a reusable behaviour kit in place of the hand-written kits written for each PR (q92, q94). This is ticket 1 of 4 in `docs/plans/test_architecture/standard_behaviour_kit.md`, which lead-planner-u24 approved with notes on 2026-12-18. This ticket builds the runner, the report and the static stage. The cells (ticket 2), tests (ticket 3) and SimQ (ticket 4) stages plug in later.

## Scope
New package `tools/test_architecture/behaviour_kit/`. Nothing in it imports `src`.
1. CLI `python -m tools.test_architecture.behaviour_kit run --base <40-hex> --head <40-hex> --out <dir> [--config <yaml>] [--work-root <dir>] [--host-gate <script>]`.
   - Short shas are refused.
   - `--work-root` is where base and head are checked out as detached worktrees. It is required and must not be under `/tmp` or the root filesystem.
   - Host-specific paths (the busy_gate script) come from flags or environment variables, never from tracked files.
2. Config `tools/test_architecture/behaviour_kit/default.yaml`, validated at load:
   - the stage list and order;
   - cells as (world, seed, ticks), set to rpg-planner's ruling of 2026-12-18: crowded_frontier, frontier_living_world and urban_political x seeds 42/123/456 x 7200 ticks for the hashes, hunger rows and predation pairs; tick-time medians on seed 42 x 1000 ticks x 3 interleaved repeats, as q94 does. The matrix lives only in this config file, so a change is a reviewed data edit;
   - the anchor-key sample (empty until ticket 4).
3. Preflight:
   - mypy and pytest versions are asserted against `uv.lock` (#1045 7555724547); a mismatch is a STOP;
   - the host gate is checked (rc 9 is exit 9);
   - base and head resolve;
   - the working trees are clean before and after the run, including `data/runs`;
   - the helper shas and the config hash are recorded.
4. Stage runner:
   - Stages run strictly in series, never overlapping (busy_gate counts the kit's own pytest as heavy).
   - A stage is a small interface (name, command list, summary-line pattern, parser). Each stage writes its own `.out`.
   - A stage passes only when its `.out` is non-empty and ends in its summary line; rc 0 alone is not a pass.
   - A stage whose ticket has not landed reports "not yet automated: hand step", and the report lists it for the PR body.
5. Static stage, base vs head: ruff, mypy with a fresh `MYPY_CACHE_DIR` through `mypy_baseline filter`, `codebase.health`, and import contracts. A finding on head that base lacks is a FINDING.
6. Cleanup: the kit removes its own `data/runs` entries by run id (`tools/gate_checks/done_checker_static.py --clean-data-runs --path <id>`, S12 7412804725), its pytest basetemps once each `.out` is written (S11 7189519258), and its own worktrees. Every removed path goes into the report. Nothing outside the run's own ids is touched.
7. Report: `report.md` and `report.json`.
   - The header holds the base sha, the kitted head sha (the lead compares it with the PR head at merge check), the config hash, the tool versions and the host-slot id.
   - Then one section per stage, a FINDINGS list, a STOP list, the hand-step list, and a "paste into PR body" block.
   - Exit codes: 0 clean, 1 FINDINGS, 2 STOP, 9 host busy.
8. Rerun rule (lead Q3), report-only. `--previous-report <json>` compares the new head with the last kitted head and reports whether `src/` or `data/` changed, or the base moved with `src/` or `data/` commits. The kit says whether a rerun was needed; it does not refuse.

## Out of Scope
The cell probes (ticket 2), the @slow-aware test selector and tests stage (ticket 3), and the SimQ k0 stage (ticket 4). The world matrix is rpg-planner's (ruled 2026-12-18; changes go through the config).

## Acceptance Criteria
- AC1: unit tests (CI, no host slot, since no `src` import) cover:
  - CLI validation (short sha, `--work-root` under /tmp);
  - config validation;
  - each preflight failure mode;
  - the stage pass rule (empty `.out`, `.out` without its summary line, rc 0 without a summary);
  - serial ordering;
  - exit-code mapping;
  - the report schema;
  - the rerun rule.
- AC2: the static-stage parser is tested on a fixture cut from a real q94 section-1 output, with host paths scrubbed (mutants use the real data shape).
- AC3: cleanup is tested: only the run's own ids are removed, and the removed list is in the report.
- AC4: one real kit run on the host (with a slot from rpg-planner) on #1158's base f5eabfcb30547d3de152ecff10f3178b05c5873b and head 20318ae1e123be498699f1b56bd7dec721b83db6, static stage only. Its `report.md` is attached to the PR, and its findings are compared with q94 section 1 for the same pair, or for the nearest pair q94 ran.
- AC5: mypy and code health are clean on the new package.

## Related Tickets
TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN (ticket 2); tickets 3-4 to follow. TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS (the SimQ sample, needed by ticket 4).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md; docs/guides/delivery_process.md.

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT/ (plan.md, investigation.md, test_plan.md)
- The lane B kits q92 and q94 are on the measurement disk (food-taboos-r2); the host runs q113, q123 and q124 are under testing-branch-scope/behaviour-kit-ac4/.

## Related Code Areas
tools/test_architecture/behaviour_kit/ (new); tests/tools/ (unit tests); tools/gate_checks/done_checker_static.py (cleanup call).

## Assumptions / Open Questions
- Unit tests run on GitHub CI (owner ruling 2026-12-14: tooling that neither runs the sim nor imports src). AC4 is a host run and needs rpg-planner's HOST GO.
- After #1160's merge-conflict fix. Not on M1's critical path.

## Durable state, lifecycle and clocks
None in the sim. The kit's own run outputs live under `--out` and are listed in the report.

## Problem
Every behaviour PR gets a hand-written kit that lives only on disk, with base, head and worlds hard-coded. That costs about a seat-day per PR, and the kits drift apart.

## Approach
A tracked, parameterised runner with a stage interface, strict serial stages, a content-based pass rule and one report. The stages are added ticket by ticket.

## Revert Path
Revert the PR. No other code depends on the package until tickets 2-4.

## Implementation Notes
- Package `tools/test_architecture/behaviour_kit/`: `cli` (preflight, worktrees, stages, cleanup, report), `preflight`, `static_stage`, `runner`, `cleanup`, `report`, `rerun`, `config`/`default.yaml`, `model`.
- Host gate: checked once in preflight and again before every static command (review item 7). rc 9 at any point exits 9 and runs nothing further. The queue is not read: busy_gate already counts the queued lane's heavy words, so a second queue check would duplicate it.
- Compare rules (review item 9): a health entry on both sides whose value grew is a FINDING (report-only entries become notes); import contracts are compared by broken-contract name, so one fixed plus one newly broken is a finding.
- Nits fixed: `--work-root` and `--out` are normalised (`..` folded) before the /tmp test, `--out` is refused under /tmp, a failing `git rev-parse` is a usage error, `rerun.advise` accepts a previous report that is not an object.
- AC4 host run (queue q113, 2026-12-19 17:10-17:11Z, kit.v2.sh sha256 04f8fbf2, kit head 1754e7c77, base f5eabfcb3 vs head 20318ae1e; outputs `/mnt/data2/rpg-measure/testing-branch-scope/behaviour-kit-ac4/`). kit_rc=1 (FINDINGS, no STOP): one ruff finding on head, `tests/unit/worldbuilding/test_camp_has_wild_food_in_range.py` missing-return-type-public-function (not our file; left alone). Code health base and head `OK: 2 new, 2 worse, 147 improved, 62 gone, 3333 unchanged (4 report-only)`; import contracts 17 kept 0 broken both sides; mypy filter 0 new both sides. The queue's `rc=0` is not a pass (kit.v2.sh always exited 0); the three .rc files are the record.
- q94 comparison: no q94 section 1 exists for this pair (q94 ran the food-taboos-r2 family, base d7d6e82, heads 794ec4b3, 9b78109d, cb08d2af, f6e34db1; none is an ancestor of 20318ae1e). Nearest, out_v5 (head f6e34db1): health `OK: 2 new, 2 worse, 147 improved, 62 gone, 3333 unchanged (4 report-only)` on head and base (same as the kit's), contracts 17 kept 0 broken, mypy filter 0 new (1293 raw lines, same as the kit's), ruff_new.rows 0 against the kit's 1 (the test file above, which that family's heads did not touch). The kit and q94 agree on every summary; the one difference is a real file difference, not a method difference.
- AC5 mypy: `mypy_pkg_rc=2` in q113 was my command (tools/ has no `__init__.py`, so the package was found under two module names); mypy checked nothing. Rerun in q123 (kit.v3.sh) with `--explicit-package-bases` and `MYPYPATH=.`; CI type-checks `src/` only (Makefile typecheck-py), so this is the kit's own choice. Code health over the package: rc 0, no row for it.
- Health compare is not blind (read-only answer, testing-planner's q113 ruling item 2): `python -m codebase.health check` runs with cwd = each tree and the venv does not install `codebase`, so the import resolves to that tree's own package and `registry.REPO_ROOT` is that tree; `check` does a fresh scan (no `--from`; `reports/code_health/scan` is untracked, so a new worktree has no stale scan). Identical `.out` files mean no counted item changed: none of the 8 src files changed in f5eabfcb3..1754e7c77 has a baseline row except `src/content/schema.py` (4 rows) and `src/systems/world_systems/generator.py` (9 rows), and none of those rows moved. File selection: ruff, complexipy, ast-grep and jscpd are given the directory `src` (`scan.SCAN_ROOT`), and `line_count` measures `root / "src"`, so a new file under `src/` is scanned by all five. Existing tests: `tests/codebase/test_code_health_staged_ratchet.py::test_a_new_violation_in_a_file_without_a_row_is_rejected_with_the_ratchet_message` and `test_code_health_sarif_feedback.py::test_end_to_end_exactly_the_new_violation_is_reported` show a new file's violation as NEW with real ruff, but through a changed-file list; `test_code_health_blocking_policy.py` drives `check` through the CLI with captured tool output. No existing test runs the real directory scan that `check` uses and sees a new file as NEW, so q123 adds a scratch-tree check (`scratch_new_file_check.v1.py`: a baselined `src/old.py`, a new `src/new.py` with a bare except, real ruff through `scan.run_scan`, expects `src/new.py` under NEW and nothing worse).
- AC5 rerun (queue q123, 2026-12-19 17:18Z, kit.v3.sh sha256 513dbd57, head d3fac028c): `mypy_pkg_v3_rc=1`: two real `no-any-return` errors in the package (`preflight.py:89` returning `json.loads`, `cli.py:97` returning the untyped `capture` text; "Found 2 errors in 2 files (checked 12 source files)"). Fixed by typing `Deps.capture` and `_capture` as `Tuple[int, str]` and giving `installed_versions` a typed local; a rerun on the fixed head is queued as the next kit. `scratch_new_file_rc=0`, "new files: ['src/new.py'] worse: 0", PASS: the real directory scan (`scan.run_scan` then `ratchet.compare`, ruff only) sees a file added after the baseline as NEW. `check` filters no files before or after `run_scan` (all five scanners take the whole `src` directory; `--summary-for` only orders the summary text), so the PASS describes the path `check` takes; the other four scanners take the same root by reading, not by this run.
- AC5 final (queue q124, 2026-12-20 02:10Z, kit.v4.sh sha256 e4f4b323, head f24b6f76d): `mypy_pkg_v4_rc=0`, last line of `mypy_pkg_v4.out`: `Success: no issues found in 12 source files`. Code health over the package: `health_pkg_rc=0` (q113), no row for the package. AC4 and AC5 are met; the AC4 report is attached to the PR.
- Slip (standing rule: local pytest needs rpg-planner's host slot): on 2026-12-19, while fixing review items 7, 9 and the nits, I ran `tests/tools/test_behaviour_kit_run.py` and `tests/tools/test_behaviour_kit_parts.py` locally four times with -n 1, about 4 s each, with no slot, starting at 12:28:42Z, 12:29:26Z, 12:29:48Z and 12:29:59Z (transcript call timestamps, 2026-12-19). The tests import no `src`; the rule still applies. Reported to testing-planner; later runs go through CI or a slot.
- AC4 (host run) and AC5 (mypy, code health on the package) are still to run in a host slot; see Completion Summary once done.

## Test Summary
- `tests/tools/test_behaviour_kit_run.py` (end to end with a fake process runner) and `tests/tools/test_behaviour_kit_parts.py` (parsers on a q94 section-1 fixture, preflight, cleanup, rerun): 88 passed locally, run in 3 s with no `src` import.
- Added for review items 7, 9 and the nits: host busy between commands, health growth, contract names, dotdot paths, non-object previous report.

## Files Changed
- New: `tools/test_architecture/behaviour_kit/*`, `tests/tools/test_behaviour_kit_run.py`, `tests/tools/test_behaviour_kit_parts.py`, `tests/tools/fixtures/behaviour_kit/q94_section1/*`.
- `docs/REGISTRY.yaml` is not part of this branch (untracked on main since #1171).
## Completion Summary
The behaviour kit (`python -m tools.test_architecture.behaviour_kit run`) runs the static stage (ruff, code health, mypy through the baseline filter, import contracts) on a base and a head in detached worktrees, one command at a time, with a host-gate check before each, a fresh mypy cache, run-id-scoped cleanup, and one report (`report.md`, `report.json`) with the exit code (0 clean, 1 FINDINGS, 2 STOP, 9 host busy). The cells, tests and simq stages are reported as hand steps (kits 2 to 4). Review 7839728619 items 1-10 and the nits are fixed. AC1-AC3: 88 unit tests, CI green on f24b6f76d. AC4: q113 ran the static stage on f5eabfcb3 against 20318ae1e (kit_rc=1, one ruff finding in a test file that is not ours; no STOP; the summaries match q94's nearest pair), report attached to the PR (comment 7878793478). AC5: mypy on the package found two real no-any-return errors in q123, fixed in f24b6f76d, clean in q124 (rc 0); code health over the package rc 0. Open for later: the kit README and the queue-id snippet ride kit 3 (`BEHAVIOUR_KIT_HOST_SLOT_ID="queue $qid"`); the q113 report's host slot reads "queue unknown". Revert path: delete `tools/test_architecture/behaviour_kit/` and its two test files; nothing else imports them.
