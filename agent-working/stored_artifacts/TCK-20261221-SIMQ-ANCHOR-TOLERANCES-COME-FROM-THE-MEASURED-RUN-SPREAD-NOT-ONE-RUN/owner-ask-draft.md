# Draft owner ask: SimQ score limits (TCK-20261221-SIMQ-ANCHOR-TOLERANCES-...)

The nightly SimQ run is red on many rows. Three ways forward. Recommendation: **B**.

- **A. Wider limits from the measured spread, and re-pin.** tolerance = max(0.05, 20%, 3.50 sd sqrt(1+1/8)).
- **B. Re-pin only, limits unchanged.** Pins move to main's mean of offsets 1..8.
- **C. Run eight offsets every night and compare the mean with the pinned mean.** tolerance = max(0.05, 20%, z sd sqrt(1/8+1/8)).

| 462 scored rows (260 vary with the seed) | B | A | C (z=3.50) | C (t, 14 df: 2.98) |
|---|---|---|---|---|
| rows whose limit widens | 0 | 118 | 59 | 44 |
| widening, median / max | - | 2.1x / 12.6x | 1.4x / 5.9x | 1.35x / 5.1x |
| limit over 50% / 100% of the score | 0 / 0 | 53 / 20 | 18 / 5 | 13 / 3 |
| shift caught 80% of the time, median row | 0.091 | 0.120 | 0.089 | 0.087 |
| same, median of rows that vary | 0.144 | 0.225 | 0.147 | 0.141 |
| noise reds per nightly | about 21 | about 1.7 (2.6 nominal) | about 0.9 (nominal) | about 2.6 (nominal) |
| known shift flagged | PROGRESSION, SOCIAL | none | none | none |
| nightly CI | 16 runner-min | 16 | about 122 | about 122 |

"Noise reds" means reds when an unrelated change re-rolls the runs: unchanged code repeats its scores exactly. A's and B's rates are measured (leave one offset out, 0.64% and 8.12% of varying rows); C's cannot be measured from one set of eight and is the t-distribution's figure.

Known shift = d0cbc87de on urban_political_seed456_1000t: NARRATIVE +0.074, PROGRESSION +0.184, SOCIAL +0.374 (means). B's SOCIAL red is mostly noise (sd 5.3). Under C the mean shifts are all inside the limit (PROGRESSION 0.18 against 0.54).

Why B: it loosens nothing and costs nothing more. A removes noise reds mostly by no longer seeing changes on the rows that vary. C is better than A, but costs about 7.6x the nightly CI, needs the runtime-seed runner built on main, and still misses the known shift.

B's cost, plainly: the noisy rows keep going red when unrelated merges re-roll them, and drift returns as main moves, so nightly reds still have to be read. The re-pin does not fix that. On last night's older commit (40516c415), reds are 143 with today's pins and 95 after re-pinning at a166462ad.

Limits of these numbers:
- Runtime-seed offsets understate the spread: 202 of 462 rows do not vary at all (TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START).
- One sha, one set of eight. A rerun repeated every score (81/81 keys), but the end state differed on 2 keys (urban_political_seed42_1000t, _2000t): cause being investigated.
- C's cross-merge reds are unknown: the nightly only has k0.
- C's and B's 80%-shift figures are a normal approximation, the same formula for all three.
- C changes the nightly only; the pytest anchor tests still run one offset against the pin.
- A re-pin must use rows measured on main at the time it is made.
- The ticket's acceptance criterion 2 was changed: false reds are measured by leaving one offset out; reds across merges are reported under their own name.
