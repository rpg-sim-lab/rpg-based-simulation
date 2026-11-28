---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT
phase: open
date: 2026-11-28
tags: [cognition]
---

# TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT

## Title
An ordinary observer can't see a still small body at any distance, or a still medium one at night beyond touch: calibrate the perception gate (PERC 3a).

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-28. HARD, M1 (rpg-designer ruling drafts/rpg-designer-perc-gate-calibration-ruling.md, sha256 4015c410), found by PERC-02b's probe (TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION, executed; perc02b_gap/probe_c.out).
The cause is a structural cap in the 02a gate (inspected): score = sense × signal × (1 − 0.02·d) × terrain × (0.5 + 0.5·alertness), threshold 0.2. perception_signals gives a small body visibility "low" (0.3), and baseline vision is "medium" (0.6), so the best case is 0.18 < 0.2. A still goblin, spider or small plant-eater is never seen by an ordinary observer at any distance; only touch at distance 1. At night vision drops 2 rungs to low (0.3), so a still medium body gets 0.3 × 0.6 = 0.18 too, and is seen only at touch.
Probe facts: a still small goblin at Chebyshev 2 is not perceived by day (conf 0.0); a still medium hostile at night is perceived only at d = 1, and by day at 1-6.
This is a common-sense violation already on main. PERC-02b would spread it to every decision, so this lands BEFORE PERC-02b's own-job run.

## Scope
- Calibrate the gate so the ACs hold. Lane proposes the data values; rpg-designer approves them before code.
- Move the threshold, distance fall-off, night steps and size/visibility levels to data/ (sim settings belong in data).
- A table test, Bible ch04 / world rule PERC-02 / parity / divergence text.

## Out of Scope
- Stealth, weather (separate tickets).

## Acceptance Criteria
- AC1 (day, baseline observer, still target, no touch): small perceived at >= 4 tiles, medium at >= 8, large at >= 12; not at 40.
- AC2 (night, no night_vision): still medium AND small perceived at >= 2 (touch already covers 1); moving targets further via noise, as today.
- AC3: size order kept: large > medium > small at the same distance.
- AC4: the threshold, fall-off, night steps and size levels live in data/, loaded and validated.
- Measured signal (own-job): perceived hostiles/prey plus hunts and engagements started, 3 gate worlds s42 1000 t, base vs fix. A collapse to 0 = STOP.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (3b; its S3/S4 rows become strict xfail citing this ticket and flip when this lands)
- TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY (02a, the gate's origin)
- overlap scan: search_docs not run at filing; none known.

## Related Docs
- docs/world_rules/ (PERC-02), docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc02b_gap/probe_c.py, probe_c.out; reds_outside_owner_list.md (b478c253)

## Related Code Areas
- src/world/perception/gate.py, perception_signals, src/engine/appraisal.py (perceives)

## Assumptions / Open Questions
- Run hashes move on every world (more bodies perceived); no golden pins expected (as in births), and any pin that moves = an owner ask.

## Durable state, lifecycle and clocks
- None new (data-file settings only).

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
