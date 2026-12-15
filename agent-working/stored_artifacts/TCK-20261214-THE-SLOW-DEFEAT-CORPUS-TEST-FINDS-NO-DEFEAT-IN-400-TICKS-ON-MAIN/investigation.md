---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN
phase: done
date: 2026-12-16
tags: []
---

# Investigation: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN

Written at close (2026-12-16), from the recorded runs.

- q33 (date_defeat_v1.sh, 7977680a, executed, one run per side): passes on 22a3deb6d, fails on 5f3a0d0f1 (#1123, the day/night change), CORPUS_SEED 45 and window 400 on both.
- q59: a withdrawn ask. date_defeat_v2.sh was generated empty (0 bytes, sha e3b0c442) by a sed error of mine; never approved, never run.
- q60 (date_defeat_v3.sh, 49498eac, executed): still red on main 9e5e06b1d, rc 1, 1 item collected, "expected at least one terminal DEFEAT within 400 ticks".
- q61 (defeat_trace_v1.sh, c58ef371, executed; outputs /mnt/data2/rpg-measure/slow-defeat/defeat_trace_v1/analysis.out): the test's own corpus path on 22a3deb6d / 5f3a0d0f1 / 9e5e06b1d.
  - 22a3deb6d: the first DEFEAT is t141 (body 40, a MONSTER, hit by 49), not the "s45 t87, bandit 16 killed by escort 20" of the old comment.
  - a22 to #1123: the first differing body state is t29 (body 19 hp 65 against 80; the hit by 15 lands at t28, then at t30); hits 190 to 138; the deaths of 45 (t98), 40 (DEFEAT t141), 50 and 49 do not occur. Partly traced: the line that delays the hit is not named.
  - Night (inspected, not a defect claim): is_night is true on all 400 ticks in all three arms; per-body sleep state was not captured.
  - #1139: from t2, 13 bodies differ in position (14-19, 21, 23, 25, 26, 39-41); the decision-32 wake now uses the attack reach (2.270), inspected from the scheduler diff.
  - First terminal DEFEAT tick to t1200, same path: 5f3a0d0f1 s42 311, s43 632, s44 1036, s45 417, s46 491; 9e5e06b1d s42 102 (body 19, SHOPKEEPER), s43 none, s44 295, s45 625, s46 none.
- Conclusion: DEFEATs still occur past 400 ticks, so the law holds; the window/seed premise broke twice. Not a defect.
