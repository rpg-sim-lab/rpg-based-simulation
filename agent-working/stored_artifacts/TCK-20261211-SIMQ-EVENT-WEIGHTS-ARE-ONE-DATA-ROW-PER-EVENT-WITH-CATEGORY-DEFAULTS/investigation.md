---
status: historical
artifact_type: investigation
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS
phase: done
date: 2026-12-12
tags: []
---

# Investigation (steps 2 to 4; written at close from the session's work)

- Weights: the rows file holds one row per (pillar, rule). 15 rows are read by no scorer; COGNITION `subjective_divergence` is read by none either, but TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK kept it on purpose, so it stays.
- Reference volumes: the median positive weight per tick over the anchor keys with data, measured at 55f37f799.
- Identity replay over the 81 anchor runs (459 graded cells): no cell moves with no added row. The earlier proposed formula would have moved 250 to 280 cells, so it was not used.
- Rules that cannot fire (read, not run): attrition_spiral, extinction_degenerate, persistent_structure (no producer), natural_lifecycle, species_evolution, pillar_trait_milestone (the field their event reads is never filled).
- INFORMATION: `decision_diverged_by_belief` is already counted once per episode; only its text was wrong.
