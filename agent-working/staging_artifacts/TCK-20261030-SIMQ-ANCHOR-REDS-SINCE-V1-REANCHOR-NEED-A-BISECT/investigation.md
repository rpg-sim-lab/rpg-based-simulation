---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
artifact_type: investigation
tags: [simulation-quality, regression, determinism]
---

# Investigation: Scope B (GF123, FE42), before any run

Everything here is **inspected** (read from git at 19043cc2b and the window commits). Nothing has run.

## The window

`git diff --stat <c>^ <c> -- src data config` per commit in `2df2a59a6..c505357b3`:

| commit | PR | src/data/config |
|---|---|---|
| 784b5fd94 | #959 kit preflight | none |
| a9dc29cdf | #961 ticket_field_values CLI | none |
| 346c2dc78 | #955 PERC-02a, senses per species | 29 files (src/ai, src/content, src/core, src/engine..., data/content/living/{body_models,sense_profiles,species}.yaml) |
| 51a6516cf | #962 preflight flags | none |
| c505357b3 | #963 last_failure_reason write rule | 6 files (src/core/enums.py, updates.py, src/engine/movement.py, patches.py, pipeline_phases/movement.py, occupancy.py) |

The brief counts 3 src commits; only two touch src/data/config (51a6516cf is tooling). Both tests exist at 2df2a59a6.

## The tests

- GF123 `test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability` (test_corpus_diversity.py:1206 on main): world and profile `generated_frontier_3_42`, seed 123, 200 ticks, n_trials 1, audit_mode; anchors COMBAT and NARRATIVE.
- FE42 `test_frontier_extended_seed42_200t_narrative_grade_stability` (:1399): world and profile `frontier_extended`, seed 42, 200 ticks, n_trials 1, audit_mode; anchor NARRATIVE.
- Both: `_run_engine(... audit_mode=True)`, a replay through `_build_hub`, then `_snap_failure` (±1 grade band, status) and `_within_score_tolerance` (the wider of 0.05 and 20%).

## Anchors across the window (`tests/simulation_quality/fixtures/grade_anchors.json`)

| row / pillar | 2df2a59a6 | 346c2dc78^ | 346c2dc78 | c505357b3 | 19043cc2b |
|---|---|---|---|---|---|
| generated_frontier_3_42_seed123_200t COMBAT | B 0.3402 | B 0.3402 | B 0.3402 | B 0.3402 | B 0.3402 |
| generated_frontier_3_42_seed123_200t NARRATIVE | A 1.7035 | A 1.7035 | A 1.7035 | A 1.7035 | A 1.7035 |
| frontier_extended_seed42_200t NARRATIVE | A 1.715 | A 1.715 | **S 2.2778** | S 2.2778 | S 2.2778 |

#955 re-anchored three rows in the same commit: frontier_extended_seed42_200t NARRATIVE (above), and frontier_extended_seed123_200t COMBAT (B 0.189 -> 0.291) and NARRATIVE (A 1.623 -> 1.990). So FE42's anchor moves inside the window and GF123's doesn't. That bears on reading FE42: its first red (c505357b3) is against the anchor #955 set.

## Run settings from the ticket

`PYTHONHASHSEED=0`, audit_mode (set by the tests), an explicit `RPG_MEASURE_CACHE` (it belongs to `paired.py`'s tree cache; this kit doesn't use it, but sets it on /data anyway), sequential, idle host, a heavy slot via lead-planner.

## R0 (kit preflight), 2026-12-05: STATUS OK

- GO #1045 7438195195, kit at 70d5c9249; launched once; launcher pid watched to exit. Seal `/data/vboxuser/corpus-attribution/r0/out/SHA256SUMS`, sha256 3cd4793fb367fd1713296d94419fbd3acf295ae57569a11afcb2beac3512a11d (31 entries verify). kit_preflight 0 FAIL of 39; tree checks EQUAL before and after on both trees.
- Information only (executed, a preflight; R1 is where it counts). GF123 main 19043cc2b: FAIL, COMBAT 0.207071 (B, raw 41, 25 events, D 198) vs anchor B 0.3402, by score tolerance; NARRATIVE 1.865 (A). GF123 2df2a59a6: PASS, COMBAT 0.275 (B), NARRATIVE 1.482412 (A). About 20 s per run.

## Kit change after R0 (rpg-planner-ubuntu, lead agreed): GATE0 DIGEST-ONLY

When the verdict and every pillar value are equal and only the event digest differs, GATE0 says DIGEST-ONLY, with the count of differing event rows and the first differing field path (from the two kept event logs; event_id and run_id dropped as the digest drops them). That test goes on to GATE1. A verdict or pillar difference is still FLAKY and stops the test. Known sources of digest-only differences: SimulationEvent's uuid4 ids and wall-clock timestamps in payloads. Selftest scenario 4 and two offline tests cover it.

## R1 (steps 0-2, gated), 2026-12-05: STATUS OK (executed)

GO #1045 7438250355, kit at 63491a786; launched once; launcher pid 324242 watched to exit. 10 arms, all positive control PASS; 8 tree checks EQUAL. Seal `/data/vboxuser/corpus-attribution/r1/out/SHA256SUMS`, sha256 aa719b7c08c090160545ada5fb6db1063c885e1a84ffcefb2bd7ae01088c761c (131 entries verify). Report `/data/vboxuser/corpus-attribution/r1/out/attribution.md`.

| test | GATE0 | GATE1 | FIRST-BAD |
|---|---|---|---|
| GF123 | DETERMINISTIC (digest 3f781691 x2) | WINDOW-OK | 346c2dc78 (#955) |
| FE42 | DETERMINISTIC (digest 0bee96f3 x2) | WINDOW-OK | 346c2dc78 (#955) |

- #963 (c505357b3) gives the SAME event digest as #955 (346c2dc78) on both worlds (GF123 12d669a7, FE42 c1fe51ca): it does not touch these runs.
- GF123, failing pillar COMBAT (anchor B 0.340206, unchanged across the window): 2df2a59a6 0.275000 B (fits); 346c2dc78 0.186869 B (band ok, tolerance NO, -45%); 19043cc2b 0.207071 B (tolerance NO, -39%). The test fails on score tolerance, not on the band. Other pillars moving at #955: ECONOMY recovers (0.614 -> 0.671), PROGRESSION 0.505 A -> 0.288 B, WORLD 0.45 B -> 0.57 A; NARRATIVE stays in (1.482 -> 1.543).
- FE42, failing pillar NARRATIVE: 2df2a59a6 1.671717 A vs its own anchor A 1.715 (fits); 346c2dc78 1.590000 A vs its own (new) anchor S 2.277778 (NO, -30%), but vs the OLD anchor A 1.715 it fits; 19043cc2b 1.431472 A vs S 2.277778 (NO), vs the old A 1.715 it fits (-16.5%). No arm reaches the new anchor: the S 2.2778 that #955 wrote is not reproduced at #955 itself in a single process.
- Inspected: #955's commit message gives its re-anchor source as a run on "Main (bb26e4e5f)"; bb26e4e5f is an ancestor of 2df2a59a6, and 2df2a59a6 gives 1.672 here, not ~2.28. Not run at bb26e4e5f; how 2.2778 was obtained (trial count, process, suite) is open.
- Single-process caveat as printed in the report: EXIT-CODE-2 in CI was "fails and passes on the same sha"; DETERMINISTIC alone does not rule out a suite-order or host effect.

## Reading with rpg-designer-ubuntu (2026-12-05), delivered as planner draft 77c43527, #1045 7438383064

GF123 (a) candidate unproven; FE42 (c) leaning pin defect. Inspected: #955's anchors were written at branch commit fbc9e2f0e (the only PR commit touching grade_anchors.json), whose tree has neither #954 nor #958 (64 src/data/config files differ from 346c2dc78); the measurement's trial count and process are not recorded.

## R2 (READ 1: one tree, fbc9e2f0e), 2026-12-05: STATUS OK (executed)

GO #1045 7438444627, kit at b64432670, R2 logged at #1045 7438485276; launcher pid 335946 watched to exit; tree EQUAL before and after. Seal `/data/vboxuser/corpus-attribution/r2/out/SHA256SUMS` sha256 fc4978234462924099d8af8654e9c8602b6e4b53ec775b5d19e57a60cbe96aae (40 entries). Report `r2/out/tree_read.md`.

- FE42 PASS: NARRATIVE 2.277778 S = its anchor exactly. The pin was right for its own tree; the cause lies in fbc9e2f0e..346c2dc78.
- GF123 PASS: COMBAT 0.275000, NARRATIVE 1.482412; event digest 3986403733910a27, byte-identical to 2df2a59a6's. 02a at fbc9e2f0e and main's #949/#952/#953/#954/#958 each leave GF123's run unchanged; the COMBAT drop appears only in their combination.
- FE123 FAIL on PROGRESSION 0.589595 A vs B 0.424051 (the row #955 did not re-pin); COMBAT 0.291429 and NARRATIVE 1.989848 equal the re-pinned anchors exactly.
- Arm list for fbc9e2f0e..346c2dc78 (14 first-parent src commits: merges of #949+#952, #953, #954, #958 and ten 02a commits) proposed to rpg-planner-ubuntu; no arm run.

## R3 (sweep fbc9e2f0e..346c2dc78), kit ready, not run

rpg-planner (u24) chose the full first-parent sweep; FE123 stays out (it already fails at fbc9e2f0e). Launcher mode `sweep <GO>`, root r3: the 14 first-parent src/data/config commits of #955's branch after fbc9e2f0e, in order (`git log --first-parent --reverse fbc9e2f0e..1c67ba344 -- src data config`; 1c67ba344 equals 346c2dc78 in src/data/config), each a fresh archive with tree checks before and after, FE42 then GF123 one process each (28 processes). A bad arm is VOID alone. The summary's `sweep` mode prints each test's own pillars per arm between fbc9e2f0e's values (r2, read only) and 346c2dc78's (r1, read only), and names ONE STEP at an arm, or IN STEPS, with missing arms listed.

## R3 (sweep fbc9e2f0e..346c2dc78), 2026-12-05: STATUS OK (executed)

GO #1045 7439017552, kit at d48039ae3; launched once after impl-1's set wrote ALLDONE; launcher pid 364454 watched to exit. 28 processes, all positive control PASS; 28 tree checks EQUAL. Seal `/data/vboxuser/corpus-attribution/r3/out/SHA256SUMS` sha256 097cdd757660746c088db227583ebef98935e40346d5ca432d0bca3061c701a5 (367 entries). Report `r3/out/sweep.md`.

| test | leaves fbc9e2f0e's value | reaches 346c2dc78's value |
|---|---|---|
| FE42 (NARRATIVE) | a05 3c66388af (02a: touch channel): 2.277778 S -> 1.522843 A, FAIL | a07 7e89d0ab8 (02a: moving is the step clock): 1.590000 A |
| GF123 (COMBAT; NARRATIVE) | a07 7e89d0ab8: COMBAT 0.275 -> 0.248677, FAIL; NARRATIVE 1.482 -> 1.658 | a12 9aa089906 (merge bringing #958): COMBAT 0.186869, NARRATIVE 1.542714 |

- a01 (#949+#952), a02 (#953), a03 and a04 (#954) leave both tests byte-identical to fbc9e2f0e.
- FE42's anchor was right for its tree and went stale through 02a's own later commits (a05, a07), which were never re-pinned.
- GF123's drop is 02a's moving-signal change (a07), then the 02a x #958 interaction (a12); #958 alone (2df2a59a6) and the night-sight penalty (in fbc9e2f0e) each leave GF123 unchanged.
- Cause class for the three change points: rpg-designer-ubuntu's call.

## Cause classes after R3 (agreed with rpg-designer-ubuntu, 2026-12-05)

"FE42: (a) intended (touch a05 + step clock a07, both ruled PERC-02a); the 2.2778 pin was right for fbc9e2f0e and was not re-read after them. GF123: (a) intended for a07; a12 lawful combination, split unattributed and not pursued."

- a05 touch (3c66388af): within the designer's PERC-02 touch ruling (2026-11-18). Inspected: the gate's only callers (appraisal.py:57, tactical.py:92) read `.perceived` only, so the touch-only 1.0 score changes nothing; callers without `reach` fall back to Manhattan distance (narrower than the ruling).
- a07 step clock (7e89d0ab8): applies the provisional ruling (moving = a move within MOVING_WINDOW = 3 ticks) and corrects a defect: before it, `moved_recently` was only ever set True (movement.py:127, :406; pipeline_phases/movement.py:460), so a body that moved once read "moving" for the rest of the run. At a07 a yield does not stamp last_moved_tick (main does), narrower than the law.
- Correction to the earlier GF123 reading: the night clock and 2.210's night penalty (fbc9e2f0e, a01-a04) leave GF123 byte-identical; the cause is a07 then a12.
- a07 -> a12 (#958 merge): both parts are ruled behaviour, so the end state is lawful; the split between them stays unattributed. A count of #958's events was not proposed (it measures reach, not effect).
- Process defect: #955's three anchor rows were not re-read after a05/a07 landed on the branch (the PR body's promised re-read is unrecorded). Re-anchoring is an owner ask.
- Which #958 behaviour interacts at a12: not named. Inspected: the merge adds no src lines of its own (`git show --cc` empty); #958's quiet-spell removal acts on the congestion blocker, inferred from navigation.wait_count >= 5 or oscillation_count >= 3, inputs a07's movement changes can feed (candidate coupling, not shown). Executed, read-only: 3 resolve_blocker projects are abandoned in GF123 at fbc9e2f0e, a11 and a12 alike; the event stream and decision trace record no blocker removals, so the logs cannot show #958 firing. Planner write-up: drafts/rpg-planner-ubuntu-brief-a-class-reading-2026-12-05.md (290ecf5c). READ 2 dropped by rpg-planner (u24).
