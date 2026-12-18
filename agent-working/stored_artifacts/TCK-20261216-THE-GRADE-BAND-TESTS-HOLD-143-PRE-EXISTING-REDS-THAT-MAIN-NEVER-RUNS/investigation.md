---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS
artifact_type: investigation
tags: [simulation-quality]
---

# Investigation: the 143 grade band reds (written at close)

Data only: no engine run, no pytest, nothing that imports src. Inputs: `k0_vs_fixture_data_only.tsv` at 3f23ec91b (measured on c6952a0ca), git history of `grade_anchors.json`, the two re-anchor `provenance.tsv` files, and CI job logs and junit of this repository. Scripts and downloads: /mnt/data2/rpg-measure/band-reds.Ufh6/ (parse_drift_v1.py 337a00bf771c; anchor_history_v1.py 4d037dac8823; join_v1.py 11f4ee6fddca; offset0_v1.py 50f06619cc42; table_v1.py 5ae96ffd6247; ). Row data: `table.tsv` beside this file.

## 1. A known annotation does not pass (inspected)

`_pillar_failures` appends the note to the failure: `score.append(f"  {verdict.message}{_ceiling_note(run_key, verdict.pillar)}")`, and `_assert_pillars` ends with `assert not score`. `SCORE_TOLERANCE_OVERRIDES` adds no pass for these. So the count is **143**, of which 67 carry a note (tick_budget 50, corrected 7, flag_gated 6, watchdog_variance 4) and 76 do not.

## 2. Groups (sum 143)

| Group | Rows | With note | Cause, one line | Evidence | Action |
|---|---|---|---|---|---|
| G1 data status changed | 5 | 0 | An anchored pillar gained or lost its data at #1133 or #1139 (min_events 3) | executed (CI logs) | re-anchor after M1 under a data-status ruling |
| G2 red since #1133, value unchanged | 34 | 14 | Green at 8701f6b36, red at b18564299 (#1133 engage verdicts), same value since | executed | re-anchor after M1; 2 core-down rows traced first |
| G3 red since #1133, moved again at #1139 | 37 | 23 | Red at #1133, value changed again at 9e5e06b1d (#1139 held pursuits) | executed | re-anchor after M1; 9 core-down rows traced first |
| G4 first red at #1139 | 24 | 13 | Green through 62efea1f8, red at 9e5e06b1d | executed | re-anchor after M1; 6 core-down rows traced first |
| G5 fast list, not visible in CI | 15 | 11 | Its key fails on a data status first, which hides the score asserts | inferred (#1133 or #1139) | re-anchor after M1; 4 core-down rows traced first |
| G6 slow list, never run in CI | 28 | 6 | No CI history. Cause not attributable from stored data | inferred (#1133 or #1139) | re-anchor after M1; 6 core-down rows traced first |

What holds for every score row (138): at the anchor's own measuring tree, offset 0 was inside tolerance of the anchor (`offset0_score` in the re-anchor provenance, inspected). So none is red because the anchor is a mean over offsets; each value moved after it was anchored.

What holds for every row CI can see (100): none of the 143 was red in any main push from 964f21737 (the last bulk re-anchor) through 8701f6b36. The 9 keys red there hold other pairs. The fast list went from 9 failing keys to 41 at b18564299 and 42 at 9e5e06b1d. Both merges are the next first-parent commit after the last green-for-these-rows one. The anchors are 2 to 4 days old: 964f21737 set most, f01e918a9 and cbe8613c4 the rest.

## 3. CI state on main

- **The scheduled slow job is red on none of the 143.** It runs `-m "slow or extra_slow"`: the fast band test is not slow-marked, so it is not collected, and all 18 `long_run` params SKIP with "Calibration report not found" (junit of runs 49713997438, 49472608145, 49218351126, 49189813880; executed). That run's "failure" comes from other tests.
- **The push job "SimQ grade-anchor drift (informational)" in test.yml does run them** (`make simq-full-audit-full`, re-runs the engine, `-m "not slow"`). It has been red on the #1133 rows since run 49441319341 (b18564299, 2026-12-15 01:47Z) and on the #1139 rows since run 49586926711 (9e5e06b1d, 2026-12-15 16:16Z). `continue-on-error` plus `|| true` shows it green.
- Correction to the ticket text: the 4 `urban_political_selfmodel_execution_probe` rows are not read by nothing. `test_urban_political_selfmodel_execution_isolated_grade_anchor` reads them, and CI shows them red.
- `long_run` runs nowhere in CI, so 28 rows have no automatic reader at all.

## 4. Core pillars: what to watch

No COGNITION row. COMBAT: 10 rows, **9 down**, 1 up. PROGRESSION: 30 rows, **18 down**, 12 up. The 27 core-down rows are marked `core_flag=core-down` in the table.

No row is shown to be a regression, and none can be shown to be only a stale anchor: both causing merges changed behaviour on purpose and their tickets traced a sample of cells (#1133's three grade drops; #1139's five cells), not these rows. Largest drops (anchor to k0):

- COMBAT: hero_guild s42 500t .130 to .056 and 1000t .128 to .062; urban s123 1000t .276 to .143; urban s456 500t .173 to .093.
- PROGRESSION: frontier_marches s456 200t 2.43 to 1.31; crowded s456 200t 3.18 to 1.98; generated_frontier s456 200t 3.32 to 2.26; scale_stress 2.44 to 1.42; urban s456 500t .315 to .080.
- frontier_marches s456 200t and generated_frontier s456 200t also LOST their AGENCY data (fewer than 3 events) while PROGRESSION fell. That reads as less activity in those runs, not a scoring artefact (inferred).

## 5. Two keys differ between hosts (observed, not traced)

k0 and CI run 49693718476 are both commit c6952a0ca. 89 score rows agree to full precision. 6 do not: urban_political s456 500t COMBAT, PROGRESSION (.080 against -.016), SOCIAL, INFORMATION, NARRATIVE, and frontier_marches s456 200t INFORMATION (1.0 against 1.7). CI repeats its own value on every later push. So an anchor for these two keys may not hold on the other host.

## 6. Recommendation

1. No known annotations: these rows already fail with or without one.
2. One re-anchor of the 143 after M1, after a paired trace of the core-down rows that matter (start with the list in section 4). No anchor change now.
3. No defect ticket from this data alone. Two follow-ups for rpg-planner to file or route: the two-host difference (section 5), and the CI blind spot (drift job always green; `long_run` never runs), which is a testing-planner question.

## Owner ask, draft for the lead

> The grade tests carry 143 more reds on top of cell 3. All appeared in the two combat merges of 12-15 (#1133, #1139) as far as CI can see; none is older. CI runs most of them on every push but reports the job green. No COGNITION row. COMBAT is down on 9 of 10 rows and PROGRESSION on 18 of 30. We cannot say from stored data whether any of those drops is a defect. Choose: (A, recommended) leave the anchors, and after M1 trace the largest COMBAT and PROGRESSION drops, then re-anchor all 143 once. (B) trace those drops before M1. (C) re-anchor after M1 without a trace.
