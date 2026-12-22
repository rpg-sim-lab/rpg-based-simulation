---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
artifact_type: investigation
tags: [calibration, regression]
---

# Results of spread run 51050927715 (executed in CI; PROVISIONAL until rpg-planner rules on check 3)

Kit evidence/simq-spread-kit 6d40f35d58fa00228c3e174b169b1e0a0ea27291. Set A = a166462ad, mode R, k0..k8. Data, analyze.py and table: /mnt/data2/rpg-measure/simq-spread-51050927715/.

## Checks
1. 747 rows (729 + 9 + 9), all exit 0, audit_mode and signals_zeroed true, right sha in each, no duplicate: PASS.
2. frontier_living_world_seed42_200t k1 vs k2: fingerprint and pillar vector differ: PASS.
3. Rerun of job k=1 (81 new run ids): fingerprint_hash, pillars and overall identical 81/81; end_state_hash identical 79/81. DIFFER: urban_political_seed42_1000t, urban_political_seed42_2000t. FAIL as stated. Cause not investigated (needs local state dumps).
4. One end_state_hash over all 9 offsets: 11/81 (q13: 52/81 over 8, other sha and kit; not compared further).

## Rule (mean k1..k8; tol = max(0.05, 0.20|mean|, 3.50 sd sqrt(1+1/8)))
Scored rows 462: sd>0 260, sd=0 202; at_the_line 6; 16 rows change status over k0..k8.

False red, leave one offset out (seed noise only, band and score):

| rows | old | z=3.50 | z=2 | z=3 |
|---|---|---|---|---|
| all (4158) | 4.57% | 0.36% | 0.84% | 0.46% |
| sd>0 (2340) | 8.12% | 0.64% | 1.50% | 0.81% |
| sd=0 (1818) | 0% | 0% | 0% | 0% |

Expected noise reds per nightly: 2.60 at the nominal 1% x 260 rows (1.7 at the measured 0.64%; old rule 21).

Widening: 118 rows widen; new/old median 2.1, q3 3.1, max 12.6; 53 rows get a tolerance above 50% of the score and 20 above 100% (old: 0 and 0). This loosens a gate: owner's decision.

## Cross-merge reds (nightly 50841465212, 40516c415, k0; not a false-red rate)
The script reproduces the nightly's 142 with the anchors at 40516c415; with a166462ad's anchors (changed by #1209, #1203) it is 143.

| pins | tolerance | reds | of which score, sd=0 | score, sd>0 |
|---|---|---|---|---|
| committed | old | 143 | 38 | 93 |
| committed | new | 114 | 38 | 64 |
| re-pinned A | old | 95 | 26 | 60 |
| re-pinned A | new | 66 | 26 | 31 |

The rest are gained or lost data. The rule alone turns no sd=0 red green.

## Known shift, urban_political_seed456_1000t (pins fitted on 8a9d9dec8, d0cbc87de judged)
New rule: no pillar's k0 is red. Old rule: PROGRESSION (mean shift +0.184, 8/9 offsets red) and SOCIAL (+0.374, 6/9, sd 5.3) are red at k0. NARRATIVE (+0.074, the reference row): not red at k0 under either (old 5/9, new 0/9).

## Detection (smallest upward shift that fails 8 of 9 values), median
all rows: old 0.097, new 0.120 (q3 0.55 to 0.61). sd>0 rows: old 0.147, new 0.219 (q3 0.62 to 0.86).

## Limits
Runtime-seed offsets understate the spread (see TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START). One sha. z was fixed before the data.
