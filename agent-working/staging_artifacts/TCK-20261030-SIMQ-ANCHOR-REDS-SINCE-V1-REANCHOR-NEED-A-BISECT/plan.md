---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
artifact_type: plan
tags: [simulation-quality, regression, determinism]
---

# Plan: Scope B, attribution read for GF123 and FE42

Dispatch: rpg-planner-ubuntu, owner #1045 7438036341 item (2), brief #1045 7438053250. Read only: no src, test, anchor or known-entry change.
Nothing runs before rpg-planner-ubuntu checks the record set and lead-planner's GO id for that run set is on #1045. What has been read so far, with no run, is in `investigation.md`.

## Kit (new files in `tools/rpg_measure/`, local commits only)

1. `corpus_test_tally_spy.py`, one process = one test on one frozen tree. The name carries the gate word `tally_spy`.
   - It runs with cwd = the tree, PYTHONPATH = the tree, `PYTHONDONTWRITEBYTECODE=1 python -B`, `PYTHONHASHSEED=0`, and `RPG_MEASURE_CACHE` set to a /data dir (the ticket's run settings).
   - It imports the TREE's own `tests.unit.worldassembly.test_corpus_diversity` and calls the TREE's own test function by name (GF123 or FE42), as pytest would: the test's world, profile, seed, ticks, anchors, band check and tolerance check, all from that commit. Nothing is reimplemented, so there is no skew between commits' helpers.
   - The test's verdict is its own: PASS if the function returns; FAIL with the test's AssertionError text if it raises. Any other exception is recorded as ERROR and the arm is VOID.
   - To see the per-pillar values, two in-memory wraps, no file edited:
     - `tools.calibrate_simq._build_hub`: the test imports it inside its body at call time, so the module attribute is read then. The wrapper calls the real one and wraps `get_quality_report` on that hub instance. It records the full report it returns: every pillar's raw_score, event_count, normalized_score, grade, status and min_events, plus each accumulator's `last_event_tick` and the hub's final tick.
     - `tools.calibrate_simq._run_engine`: the wrapper calls the real one and records the run dir it returns.
   - The anchors the test compared against: the tree's own `_anchor(run_key, pillar)` for the test's pillars, read once by the spy (the same fixture file the test read).
   - Event-stream digest for determinism: sha256 over the run's `simulation_events.jsonl` with `event_id` and `run_id` dropped from each row (both are fresh per process). Also a per-event-type histogram.
   - The engine's `data/runs` is MOVED out of the tree into the out dir (nothing deleted). A size+mtime snapshot of every tree path before and after; a change is a VOID.
   - Positive control inside the spy, for every pillar the test checks:
     - normalized_score == raw_score / D, with D = max(tick // 4, last_event_tick) (or tick when nothing was scored), exactly as `QualityReportBuilder.build` computes it. If a tree's builder differs from that formula, this fails loudly and I report it, rather than adapting.
     - the wrap captured exactly one report per trial (n_trials = 1).
   - Prints `CORPUS TALLY OK <test> <verdict>` or `CORPUS TALLY VOID: <why>` (exit 1).
2. `corpus_attribution_summary.py`, stdlib. Per test, one table across the arms:
   - commit, verdict and assertion text;
   - per failing or anchored pillar: live score and grade; the commit's own anchor and grade; the anchor band (±1 grade) and the 20%/0.05 tolerance, as the commit's test applied them;
   - the event-stream digest, and the determinism line comparing main run 1 with main run 2: per-pillar values equal, and digest equal.
   Plus the gate lines: determinism PASS/FLAKY; positive control PASS/WINDOW-WRONG; first bad commit. It names no cause.
3. `corpus_attribution_launch.sh`, from the SOCIAL launcher: `dry | run <GO>`; a fresh root (STOP if it exists); fresh git archives of the four trees (19043cc2b, 2df2a59a6, 346c2dc78, c505357b3); ls-tree tree checks before and after; each process ONE AT A TIME in its own `systemd-run --user --scope` (MemoryMax=3G, no swap) under `taskset -c 4-5`, `setsid`, `timeout`; host_ok before each (nothing else pinned to 4-5, MemAvailable >= 3 GB); TMPDIR on /data; seal last; deletes nothing.
4. A manifest for `kit_preflight.py` (fixture: GF123 on two trees; the preflight caps ticks, so the fixture uses the test function at the test's own 200 ticks only if the cap allows. Otherwise see "Preflight" below), and a fast offline unit test of the summary.

## Runs (proposal: ONE record set for steps 0-2, gated inside the launcher)

Order per test (GF123 first, then FE42), one process at a time:
1. main 19043cc2b, run 1; 2. main 19043cc2b, run 2. Gate 0: if the two differ in any pillar value or in the event digest, that test is FLAKY: STOP for that test (its later arms don't run).
3. 2df2a59a6; 4. c505357b3. Gate 1: the test must PASS at 2df2a59a6 and FAIL at c505357b3. If not, WINDOW-WRONG: STOP for that test.
5. 346c2dc78. Step 2: it runs only if both gates passed for that test. With two src commits in the window, it alone decides: FAIL there means #955 is the first bad commit; PASS there means c505357b3 (#963).

That is at most 5 processes per test, 10 in all. Step 3 needs no extra run: main's values come from runs 1-2, executed.
If you prefer the brief's split (steps 0-1 first, then step 2 under its own GO), drop arm 5 from the first set; it costs one more GO round.

## Preflight (R0 for this kit)

As for the SOCIAL kit: `kit_preflight.py` on two trees (main and 2df2a59a6), and the spy must pass its own positive control in the fixture. The test functions run 200 ticks, fixed in their bodies, so a short fixture is not possible without editing the test. So I propose `--ticks 200` with the fixture = GF123 (the smaller world), which is a real run of the test. The fixture output is kept (as with SOCIAL, via a keep dir), and if the preflight passes it can count as nothing more than a preflight. The real runs are R1.

## Notes for the read (inspected, from investigation.md)

- FE42's NARRATIVE anchor was changed BY #955 itself (A 1.715 -> S 2.278 at 346c2dc78). So FE42 at 2df2a59a6 is judged against A 1.715, and at 346c2dc78 onwards against S 2.278. The table shows both the commit's own anchor and main's anchor next to each live value, so "leaves its band" is read against each.
- GF123's anchors (COMBAT B 0.340, NARRATIVE A 1.704) are unchanged across the window and main.
- Determinism here is one fresh process per run. The EXIT-CODE-2 entry says "fails and passes on the same sha" in CI, where the tests share a process with others. A single-process run can't reproduce a suite-order effect, so "deterministic alone" does not refute "flaky in the suite". I'll say so in the report.

## Output

The report, per test, as the brief asks, with every number labelled executed or inspected. Cause class (a)/(b)/(c) with rpg-designer-ubuntu pairing on (a)/(b). Delivered to rpg-planner-ubuntu by 2026-12-09.

## Accepted design and the conditions (rpg-planner-ubuntu and lead, 2026-12-05)

- ONE record set for steps 0-2, gates inside the launcher (the brief's STOPs kept as gates). A gate STOP stops only its own test.
- Additions: FE42 at 346c2dc78 is shown against BOTH the old anchor (A 1.715, 2df2a59a6's) and #955's new one (S 2.2778); every pillar per arm is recorded; GATE0 compares the verdict, the per-pillar values and the event digest, and names what differed; if GATE0 is DETERMINISTIC and GATE1 says WINDOW-WRONG, report and stop (a suite-order run is the planner's later call).
- The report states plainly: EXIT-CODE-2 in CI was "fails and passes on the same sha", so a single-process DETERMINISTIC narrows the cause and does not rule out a suite-order or host effect (printed in every test section of the summary).
- `selftest` mode (no simulation, stub arm outputs in a temp dir) shows the gate path. Scenario 1 (GF123 flaky, FE42 normal): GF123 stops after GATE0, FE42 runs all five arms. Scenario 2 (GF123 window wrong, FE42 flaky): GF123 stops after GATE1, FE42 after GATE0. Scenario 3 (both normal): both run all five arms, FIRST-BAD named. Every outcome is a labelled GATE line in the log and the report; the launcher exits 0.
- The band/tolerance rule the summary applies to a non-own anchor must reproduce each arm's own verdict on its own anchor; otherwise "RULE MISMATCH" is printed.
- Lead reads the plan and the kit from a pushed sha (S2) before each GO.

## READ 1 (rpg-planner's choice, relayed 2026-12-05): one tree, fbc9e2f0e

- Tree fbc9e2f0ede37e8164ea948bf3580c1199cbe789: PR #955's branch commit that wrote the three anchors (not on main; in the shared object store). Scoring code, calibrate_simq, the compare helpers and test_corpus_diversity.py equal 2df2a59a6's there (git diff empty); only the fixture differs.
- Launcher mode `tree <GO>`: root r2, one fresh archive, FE42 then GF123 then FE123 (`test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability`, present at that tree), ONE process each, no gates (no determinism pair). The summary's `single` mode reads each test's pillars against THAT tree's own fixture anchor and writes `tree_read.md`.
- Decision after the read, per the planner: FE42 about 2.28 means the cause lies in fbc9e2f0e..346c2dc78; an arm list (src/data/config commits only) is proposed before any further run. Otherwise report and stop (no suite-order read).

## Re-anchor (owner YES #1045 7441616415 on ask 7441609976; rpg-planner ruling 7440618538 item 2)

- Scope: exactly 3 rows of grade_anchors.json: FE42 NARRATIVE S 2.2777777777777777 -> A 1.4314720812182742; GF123 COMBAT B 0.3402061855670103 -> B 0.20707070707070707; GF123 NARRATIVE A 1.7035175879396984 -> A 1.865.
- HOLD (rpg-planner-ubuntu, from u24 rpg-planner via lead): #1068 moves FE42 NARRATIVE. Order: #1063, then #1068 on main, then merge main again, then re-measure. No S2 and no run before that. A value that differs from the approved one is a fresh owner ask: STOP.
- Main 93751879e merged in (456f66547; no rebase).
- Kit (`tools/rpg_measure/reanchor_*`, manifest `reanchor_brief_a_manifest.json`):
  - `reanchor_audit_rows_keep.py`: the tree's own `simq_audit_rows.main` with `--workers 1`. Run dirs are MOVED out, not deleted; it's an in-memory swap of `delete_data_run_paths`, and the rows are unchanged.
  - `reanchor_brief_a_check.py`: the `exclude`, `pre` and `post` STOP gates.
  - `reanchor_brief_a_launch.sh`: `dry | selftest | run <GO> <tree-sha>`, root r4, ONE process. It writes the new fixture and the table into the out dir only. The repo fixture is copied in by hand only after `RESULT OK`, together with `reanchor_provenance.md`.
- The table's `moved` column is not the count of written rows.
  - GF123 NARRATIVE (1.865) is inside its current tolerance, so it is written with `moved` False.
  - Excluded pillars that miss their anchor (FE42 COMBAT, both keys' ECONOMY/INFORMATION/PROGRESSION per the ask) show `moved` True, `excluded` True, and stay at the committed anchor.
  - The post check asserts the written fixture differs in exactly the 3 rows, and that the table's non-excluded rows are exactly those 3.
