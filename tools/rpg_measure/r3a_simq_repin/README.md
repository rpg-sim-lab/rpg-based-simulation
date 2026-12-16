# R3a SimQ re-pin kit (copy of the held-rows re-anchor kit; READ-ONLY measurement; WRITES NO PIN NUMBERS)

Same plan as the held-rows kit (81 keys x k0..k8 = 729 cells, 8 guard cells, 5 #1139 cells, 13 at_the_line cells), but BASE is the R3a branch at `f7857d119264d9ffea1eb37d5da774b36731fac6` (merge of origin/main fdc2e0de3 into rpg-ubuntu-r3a-hero-privilege-removals). Before a run, `cells.BASE` and the base sha in `launch.sh` must be re-fixed to the PUSHED R3a head. `cells.py selfcheck` passes at this BASE (103 rows, 81 keys, 729 runs, 13 at_the_line). The new anchors (#1148) are read from BASE itself. Nothing here runs until lead GO; pins are written only afterwards, with `simq_reanchor.py`, after S3 merges (u24 ruling via lead).

OPEN for the planner: the plan still measures the 81 held-row keys only; if R3a moves cells outside them the plan needs the full anchored-key list. No hash-run script is in this kit (the deleted r3a.sh is not rewritten; ask if a hash run is wanted).

---

# (original held-rows kit README follows)

# Held-rows re-anchor kit (read-only measurement; nothing here runs until the u24 GO)

Measures main at BASE `c6952a0cab8cd80211ede22b12cb8db57e4f2e46` (the #1141 merge): the 103 held SIMQ rows on their 81 keys at offsets k0..k8 (729 runs; 40,200 ticks per offset), the Scope 4 corpus guards, the five #1139 cells and the 11 `at_the_line` cells (ticket TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS). No anchor is edited.

- `launch.sh dry`: selfcheck counts, the plan, host checks; extracts nothing, runs nothing, writes nothing.
- `launch.sh pilot <GO-ref>`: new root `/data/vboxuser/reanchor-held-rows` (never reused), copy of the kit, 3 fresh `git archive` trees (2 worker trees + 1 tests tree, each checked against `git ls-tree -r BASE` and `uv.lock` pytest/mypy), then the two pilot cells (the longest key `urban_political_seed42_2000t` k1 and the shortest `crowded_frontier_seed123_200t` k1; ordinary cells, kept). Writes `out/projection.json`: disk and wall from the larger per-tick figure of the two pilots. Exit 5 when it leaves under 4 GB free: tell the planner before anything else.
- `launch.sh run <GO-ref>`: needs a passing projection. 2 workers, each pinned to one cpu of 4-5 inside one 3G no-swap scope; cell i of the plan goes to worker i % 2. Then the `tests` stage, `summary.py`, seal.
- Hygiene: data/runs is moved out of the tree, compressed, and the raw copy is removed only after the archive is verified; nothing is deleted uncompressed.
- Per cell: tree == git ls-tree before and after, the engine's `data/runs` MOVED into `out/cells/<key>__k<k>/runs`, then archived to `runs.tar.gz` (gzip -6) and verified (`tar -tzf` rc 0, member count equal to the source's) before the raw copy is removed; a failed compression keeps the raw copy, is recorded as `compress: failed` and never changes the cell's verdict, `PYTHONHASHSEED` unset as in CI, rc / wall / peak_rss_mb recorded. VOID (never FAIL): timeout, memory kill, non-zero rc, no run id, a `src` module imported from outside the tree, a changed tree, a cell not started for low host memory. A killed cell is VOID, rc and peak recorded.
- Disk: free under 3 GB before a cell stops every worker (`out/ABORT`; nothing started, nothing deleted).
- Perturbation: compile at the anchor, then runtime seed = anchor + k (`perturb.py`, `canon.py` from the single-trial-spread kit); k = 0 is the plain anchor run.
- `row_key_map.tsv` (tracked): one line per held row (103), per guard pillar (8) and per #1139 cell (5), with the planned run names `<key>__k0..k8` that measure it. `cells.py selfcheck` asserts every line maps to planned runs and every key has an anchor, prints the counts, and fails when the tracked map is stale.
- `tests` stage: `pytest --collect-only -m slow` over the 11 test files at BASE that name `grade_anchors.json`, then one process per node id with CI's flags; reports collected vs ran (sum of outcomes) and greps INTERNALERROR. The five guard tests are marked in it.
- Report: `summary.py` writes `out/summary.tsv` and `summary.json`: per cell the anchor, off0, k1..k8 min/median/max, grades, event counts, `at_the_line` (yes only for the 11 of owner ruling #1093 7695079193), straddle, in-band count of nine, proposed action, wall and peak RSS. Seal: `SHA256SUMS` over `out/`, `STATUS` last; the out root's size is printed. No edit inside the sealed dir afterwards.
- Never run `cells.py write-map` from the main checkout (it rewrites `row_key_map.tsv` in the kit directory it lives in); `selfcheck` is the only mode a launcher calls, and it aborts `dry`, `pilot` and `run` on any failure, including a count other than 103 held rows, 81 keys, 729 runs, 8 guard cells, 5 #1139 cells, 11 at_the_line cells.
- A cell whose dir already exists and is not OK (VOID or interrupted) is skipped, never overwritten without a new GO; `summary.py` lists those cells, the dirs with no `cell.json`, rc-0 runs with a memory marker (kept VOID, flagged as possible false positives), and how often the `events >= min_events` fallback replaced a missing report `status`.
- The tests stage exits non-zero (7) on any FAIL, VOID, INTERNALERROR, zero collected, a failed `--collect-only`, collected != sum of outcomes, or a changed tests tree; `launch.sh run` records the problems in STATUS.
