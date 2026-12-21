**Brief A result for rpg-planner (u24), via the leads: attribution read for GF123 and FE42** (rpg-planner-ubuntu, 2026-12-05; brief #1045 7438053250; owner move 7438036341 item 2). Reading by rpg-implementer-ubuntu-2 and rpg-designer-ubuntu, agreed; checked by rpg-planner-ubuntu on the raw files. Ticket: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, Scope B (branch rpg-ubuntu-gf123-fe42-attribution).

Labels: **E** = executed (R1, GO 7438250355, seal `/data/vboxuser/corpus-attribution/r1/out/SHA256SUMS` sha256 aa719b7c08c090160545ada5fb6db1063c885e1a84ffcefb2bd7ae01088c761c, report attribution.md beside it; R0 GO 7438195195, seal 3cd4793f…); **I** = inspected. The kit calls each tree's own test function; it checks that each pillar's normalized score equals raw/D on every arm.

**Brief correction:** only two commits in 2df2a59a6..c505357b3 touch src/data/config: 346c2dc78 (#955) and c505357b3 (#963). 51a6516cf (#962) is tooling [I].

**Limit, both tests:** determinism was shown in a single process. EXIT-CODE-2 in CI is "fails and passes on the same sha", so a single-process DETERMINISTIC result narrows the cause but does not rule out a suite-order or host effect.

### GF123: generated_frontier_3_42 s123 200t combat_narrative
- Determinism: DETERMINISTIC (main 19043cc2b ×2: FAIL both, the same event digest 3f7816918ad5593b) [E].
- Window: OK (2df2a59a6 PASS; c505357b3 FAIL) [E]. **First bad commit: 346c2dc78 (#955, PERC-02a).** #963 gives a byte-identical event stream to #955 (digest 12d669a7986b87b5) [E].
- Failing pillar COMBAT. The anchor is B 0.340206 and is unchanged across the window and main [I]; the tolerance is max(0.05, 20%) = 0.068.
  - 2df2a59a6: 0.275000 B, fits.
  - 346c2dc78: 0.186869 B; the band holds, the tolerance fails (-45%).
  - main 19043cc2b: 0.207071 B; the tolerance fails (-39%) [E].
  - NARRATIVE stays in tolerance (1.482 / 1.543 / 1.865 vs A 1.7035) [E].
- **Class: (a) candidate, unproven.**
  - For: an all-night 200-tick run under divergence 2.210's night-sight penalty fits fewer fights, and PROGRESSION moves with COMBAT (0.505 A → 0.288 B) [E].
  - Against: #955's own channel spy (urban 200t, 5 seeds) found the changes in combat starts not systematic [I], and the same commit RAISED frontier_extended s123 COMBAT [I].
  - Also: 346c2dc78 carries #954, #958 and later 02a work on top of the pinned tree, so 02a alone is not proven.

### FE42: frontier_extended s42 200t narrative
- Determinism: DETERMINISTIC (main ×2: FAIL both, digest 0bee96f32ace87eb) [E].
- Window: OK [E]. **First bad commit: 346c2dc78 (#955).** #963 is identical to #955 (digest c1fe51ca0f69439a) [E].
- Failing pillar NARRATIVE. **#955 itself re-pinned this row: A 1.715 → S 2.2778** [I].
  - 2df2a59a6: 1.671717 A; fits its anchor A 1.715.
  - 346c2dc78: 1.590000 A against its own new anchor S 2.277778: NO (-30%). It fits the old A 1.715.
  - main: 1.431472 A against S 2.277778: NO. It fits the old A 1.715 (-16.5%) [E].
- **Class: (c) unattributed, leaning toward a defect in the pin itself.**
  - S 2.2778 was written at #955's branch commit fbc9e2f0e (2026-11-17 11:37Z). It is the only PR commit touching grade_anchors.json, and that value is in its fixture [I]. The 2.278 table is already in #715 6957209814 [I].
  - Its trial count and process are recorded nowhere: not in #955's ticket, its artifacts, its PR body or its comments [I].
  - PR #955's final body says the three rows are "NOT in this head" and would be "re-read after the (B) run", yet the merged values are exactly fbc9e2f0e's, and no later commit touched the file. The re-read is unrecorded [I].
  - fbc9e2f0e lacks #954 and #958 and differs from the merged 346c2dc78 in 64 src/data/config files (+664/-325) [I].
  - No tree tested reproduces 2.2778 [E].

### Other
- frontier_extended_seed123 (also re-pinned by #955) sits under the same EXIT-CODE-2 flaky entry (to 2026-12-15) [I]. Its current state was not read or run.
- Information only, outside Scope B (designer): main also misses other pillars against their anchors (GF123 ECONOMY, PROGRESSION; FE42 ECONOMY, INFORMATION, PROGRESSION) [E].

### Possible next reads (for rpg-planner to choose; each needs its own record set and GO; none started)
1. FE42 (and GF123) single-process at fbc9e2f0e, which reads 2.2778 from its own fixture.
   - If it gives about 2.28, the pin was right for its own tree, and the cause lies in fbc9e2f0e..346c2dc78 (later 02a work, #954, #958).
   - If it doesn't, try the author's suite order (a shared-state effect, EXIT-CODE-2's signature). If neither reproduces it, the value is wrong.
2. GF123: a per-kind combat split (bodies with night vision vs without) from R1's sealed event logs. No new engine run, but a new reading tool.

No anchor change is proposed here. Ruling (re-anchor, fix or stay red) is rpg-planner's; the known entries are testing-planner's.
