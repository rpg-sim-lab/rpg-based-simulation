---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
artifact_type: plan
tags: [calibration, regression]
---

# Plan (first stop: nothing has been run; no pin, tolerance or _instructions change before the owner's answer)

## What I found first (inspected, not executed)

1. Pins are not all from one run. Of 891 rows in the last full re-anchor table (TCK-20261214, sha 5f3a0d0f1): 382 are already the k1..k8 mean, 91 the k0 pair, 418 no-data.
   The tolerance is max(0.05, 0.20*|score|) either way.
2. Those offsets move the runtime seed only (kit `evidence/single-trial-spread-kit`, `perturb.py`: compile at the anchor seed, then set `state.seed = anchor + k`).
   52 of 81 keys give one body trajectory over 8 offsets (q13). Of 462 scored rows, 294 have sd = 0. So the spread is understated.
3. The nightly workflow's `confirm` job is a different perturbation: `calibrate_simq --seed anchor+k` also compiles the world with anchor+k (placement, personality, classes, resources).
4. Last scheduled nightly (run 50841465212, head 40516c415): 142 rows out of pins (130 score, 8 gained data, 4 lost data). 76 of them had sd = 0 in the kit table, 59 sd > 0, 7 had no 8 ok offsets.
   A spread-based tolerance equals the floor where sd = 0, so the rule alone cannot turn those 76 green. They are stale because main moved. A re-pin clears them; it does not stop the next drift.
5. The reference shift (8b row 4, urban_political_seed456_1000t NARRATIVE, +0.074) is about 0.26 sd (re-anchor provenance of 8b). No tolerance that is quiet under seed noise can see it, neither one run against a pin nor mean of 8 against mean of 8.
   The current rule flagged it only by a single-run swing. I expect the measured detection power to be near the false-red rate, and the plan reports that rather than tuning around it.

## Cells

81 anchor keys; one pass (one k) covers all 891 pinned rows.

| set | sha | keys | offsets | mode | runs |
|---|---|---|---|---|---|
| A | a166462ad | 81 | k0..k8 | R (runtime seed only) | 729 |
| A | a166462ad | 81 | k1..k8 | S (--seed anchor+k, compile and runtime) | 648 |
| B | 40516c415 | 81 | k0..k8 | R | 729 |
| 8b pair | d0cbc87de^ and d0cbc87de | 1 | k0..k8 | R | 18 |

Total 2124 runs. Without set S: 1476.

## Cost and where it runs: CI (repo is public)

One k0 pass on the nightly took 15.6 runner-minutes over 4 shards (about 7 min wall). So about 140 runner-min for one sha k0..k8, about 410 for all sets, well under an hour of wall time with a matrix over (k, shard).
On this host, serial: about 25 process-min per pass (upper bound from CI worker time), so about 11 h for all sets. CI it is.

The workflow cannot do it as it is: `confirm` keeps only median scores of scored pillars (no status, grade, events, end_state_hash), has only mode S, and runs serially (two shas would pass its 340 min limit).
Proposal: an `evidence/simq-spread-kit` branch (not merged, #715 7207747219) carrying a dispatch input that matrixes k x shard, takes the sha and mode, reuses the kit's `perturb.py`/`canon.py` for mode R,
and writes the spread-kit row format `simq_reanchor` already reads. Needs: your ok to push that branch and dispatch it.

## Rule, fixed before the data

- Anchor: mean of k1..k8, mode R (same compiled world as the gate's own k0 run). k0 is held out of the fit.
- Tolerance per row: max(0.05, 0.20*|mean|, z * sd * sqrt(1 + 1/8)). sd is the sample sd of the 8; the sqrt term is for judging one new run.
- z = 3.50: Student t, 7 degrees of freedom, two-sided 1% per row. Chosen now; not fitted to the control. Results at z = 2 and 3 are printed beside it for information and are not used to choose.
- Rows with any no-data offset, at_the_line rows, the letter band (+-1 grade) and the at_the_line rules stay as they are. Whether the letter band needs a spread rule is put to the owner.
- Mode S is reported as the upper bound of the spread and does not enter the rule. It is a different world layout each k, so it overstates a small start perturbation; a real start jitter is TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START (not built).

## Rates and power, defined before the data

- False red, seed noise (A): leave one out over k0..k8 per scored row: fit mean and sd on 8, judge the ninth. Rate = reds / judged, shown for all rows, sd > 0 and sd = 0, for the old rule and the new.
- Is 40516c415 a no-change control? No. 40516c415..a166462ad holds #1214, #1206 (8b) and #1203, which change src.
  A main pair with no difference in src, data, config or uv.lock exists (de12faf07 -> 0c9347c21, #1224, checked with git diff). Under audit_mode it gives identical output, so its false-red rate is 0 by construction and it measures nothing but determinism. It is not run.
  So the false-red rate is measured by the leave-one-out above (seed noise), which is the only no-change measure available.
- Cross-sha (B), reported under its own name, not as a false-red rate: pins fitted on A, B's k0 judged = "reds an unrelated merge day costs", with the merges listed. It is not used to choose z.
  This departs from the ticket's acceptance criterion 2 ("no-change control at a second main sha"); the planner or owner decides whether to reword it.
- Detection, the 8b row: pins fitted on d0cbc87de^; report whether d0cbc87de's k0 is red, and the share of its 9 offset values that are red (the power of one run).
- Detection in general: for each scored row, the smallest shift that 80% of the 9 values + shift would fail; median and quartiles, old rule against new.

## After the data

Table and both rules' numbers go into the ticket; the owner ask goes through the lead. No file in the fixture, the compare tools or the docs changes before the answer.
If approved, the change is bigger than the ticket's "files 4": the per-row tolerance must be stored and read (`simq_pillar_compare`, `simq_reanchor`, `simq_combined_reanchor`, fixture, `_instructions`, audit doc, tests). `tools/test_architecture` may route to testing-planner.

## Scope guard

No src, scorer or weight change. No new runner: the measurement reuses `calibrate_simq`, the kit and `simq_reanchor`'s row format.

## Acceptance criteria map

AC1: set A mode R table (k1..k8 mean, sd, min, max). AC2: rule and rates above. AC3: owner ask via lead. AC4: re-pin; note that the fall from 142 comes mostly from the re-pin, not the rule. AC5: table and reason if declined.

## Open for you

1. Second sha: keep 40516c415 as the cross-sha cost measure (not a control), or drop set B (saves 729 runs)?
2. Keep set S (648 runs, the understated-spread check), or drop it?
3. OK to push `evidence/simq-spread-kit` and dispatch it?
