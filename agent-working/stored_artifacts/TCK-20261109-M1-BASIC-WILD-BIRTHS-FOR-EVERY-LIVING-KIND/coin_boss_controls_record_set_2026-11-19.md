---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
artifact_type: investigation
phase: open
date: 2026-11-19
tags: []
---

# Coin/boss counter: positive-control record set (DRAFT, nothing run)

Drafted by rpg-planner-ubuntu, 2026-11-19, on lead-planner's request after S2 check #715 6997532244. Rulings: relay record sections 40-43. This is fixed before any data.

## Preconditions (all required before the run)
1. rpg-designer (u24) approves the kit at **1f2ac1a7d4fbe759fed6383817577f59189b680a**, with its comment id recorded on #715:
   - coin_boss_spy.py 57db4978…4869 (335 lines)
   - coin_boss_run.py 0aff858b…f267 (95)
   - coin_boss_summary.py 3e7e0f60…fd4b (208)
2. lead-planner's slot GO for this record set, recorded on #715 first. Its comment id is passed as `--go`.
3. Host: MemAvailable >= 3 GB, the shared busy gate clear, and no other heavy run.

## What runs
- **Tree:** a frozen tree `/data/vboxuser/births-trees/1f2ac1a7d`, made with `git archive 1f2ac1a7d | tar -x`. Before the run, `diff -rq` against a fresh archive must be CLEAN, and there must be no `data/runs`.
- **Cell:** frontier_living_world, seed 42, **500 ticks**, recording OFF. This is the same world/seed as the real re-check cell (section 43: "the controls stay on the same world as the real cells"). The ticks are short, as ruled.
- **Runner:** `coin_boss_run --mode controls --coin 5 --boss 2`. It runs 4 children in sequence, each its own process, and every one gets `--uncapped-rows`:
  1. `real`, no control;
  2. `control_coin_5`;
  3. `control_boss_2`;
  4. `control_never_fire`, coin:5 at `--control-tick` = ticks + 1,000,000, which must exit 6.
- **Output:** `/data/vboxuser/births-runs/coin-boss-controls-1f2ac1a7d/`. The tree's data/runs is moved, never deleted, to `tree-data-runs/`.
- **Launch:** a script file `run_controls.sh` in the output's parent dir. Kit words go only inside the file, never on a command line.
  - `setsid nohup run_controls.sh <go-id>`.
  - The runner runs under `systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 4-5`.
  - The watcher is the approved watch.sh pattern with `PAT=coin_boss_run|coin_boss_spy.py`, a 2.85 GiB threshold and wait-for-child.
  - After it: the summarizer `coin_boss_summary --mode controls`, then the finish-tree step (move data/runs out, then `diff -rq` against `git archive 1f2ac1a7d`; CLEAN required).
- **Estimate:** about 5 min wall time. The evidence block averaged about 3.2 min per 5000t run, and these are 4 runs × 500t, with the spied tally cost on every child. Over 30 min: stop and report.

## PASS criteria (from section 43, unchanged)
- **coin:5**, all HARD:
  - a. exit 0, and control_applied_count >= 1;
  - b. final_hash == real's, with the same world, seed and ticks;
  - c. v6 delta == 5;
  - d. last_tick_unexplained delta == 5;
  - e. unexplained count delta == (0 if real has a last-tick row, else 1);
  - f. rows before the last tick are equal (both lists uncapped here, so compared in full).
- **boss:2:** boss_max == 2 in all 3 columns; no disagreement row at the last tick; control_applied_count >= 1; final_hash == real's; exit 0.
- **never-fire:** exit 6, and control_applied_count == 0.
- **The real run of the set** must itself be valid: exit 0 (not 4, 5 or 6), wiring OK, mode_breach_count 0, untracked_ledger_moves_count 0, declared_sum_matches_end true, logging_errors [], and at least 1 coin-moving tick. If it fails, the whole set is VOID, not passed.
- **Trees:** finish-tree CLEAN.

## Reported, not bars
- The real run's v6, unexplained_total_count with rows, apply_calls vs distinct_ticks, and boss_max (expected 0/0/0).
- Wall time per child.

## Deliverable
- SHA256SUMS over the output, summary_controls.json, finish_trees.log and watcher.log.
- rpg-designer reads the output before any real cell runs.

## Result (run 2026-11-19, slot GO #715 6997699673; period n/a: planted)
- Approvals:
  - the spy and runner at 1f2ac1a7d (#715 6997586604);
  - the record set as drafted (same record);
  - the summarizer at 3d1a14a00, relayed by lead-planner.
- Run: 09:54:23 to 09:55:42 (79 s). No watcher kill. RUNNER EXIT 0, FINISH_TREE EXIT 0.
  - finish_tree.log: "CLEAN: /data/vboxuser/births-trees/1f2ac1a7d equals git archive 1f2ac1a7d4fbe759fed6383817577f59189b680a".
  - Returncodes: real 0, control_coin_5 0, control_boss_2 0, control_never_fire 6.
- Output dir: /data/vboxuser/births-runs/coin-boss-controls-1f2ac1a7d/controls/
- Seals:
  - SHA256SUMS: its self-line FAILED (the launch script hashed the file while it was being written, so the line is the empty-file hash); the other 9 files OK.
  - SHA256SUMS.v2: added afterwards, excluding itself; all OK.
  - rpg-designer accepted this as handled. The re-check script's find excludes SHA256SUMS*.
- Summary: approved summarizer 3d1a14a00 (sha256 4e04e6b4…), run over a COPY of the 9 raw files in .../summary-3d1a14a00/, so the original seals stay untouched.
  - verdict PASS (exit 0); void_reasons []; real_findings unexplained_total_count 0, boss_max 0/0/0.
  - control_coin_5 PASS (f compared in full).
  - control_boss_2 PASS.
  - control_never_fire PASS.
  - summary_controls.json sha256 be653f8dcfa1628eb1c40eb0e12d5d4dcbf0b283a15fda7ee15eaed2859f6e55, with its own SHA256SUMS (all OK).
- rpg-planner-ubuntu's raw recount agrees:
  - real: v6 0.0, 15 coin-moving ticks, 500 applies = 500 ticks.
  - coin:5: v6 5.0, last-tick unexplained 5.0, count 1, same hash 8a04b8ac….
  - boss:2: 2/2/2.
  - never-fire: exit 6, applied 0.
- LIMIT, accepted by rpg-designer: ledger_declared is 0.0 in every run (frontier s42's first birth is at t1410), so the declared-add path is not exercised by the controls. The 5000t real cell is its first live exercise, and a fault there errs to FAIL. The real-cell report gives ledger_declared and the count of entities_add with gold > 0. If newborns carry 0 coin, the record says "declared-add path not exercised live (newborn purses 0)", and that is not a fail.
- rpg-designer recounts the controls from the raw files (sent by lead-planner over the bridge) before the real cells run.
