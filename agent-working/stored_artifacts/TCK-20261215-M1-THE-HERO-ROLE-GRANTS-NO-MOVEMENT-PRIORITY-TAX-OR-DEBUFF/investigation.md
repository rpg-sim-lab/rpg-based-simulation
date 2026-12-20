---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF
artifact_type: investigation
phase: done
date: 2026-12-21
tags: []
---

# investigation for TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF

Written at close from the ticket and the run records; not a pre-implementation document.

## Findings
- No caller of the sovereignty service in `src/` or `tools/` (grep and output in the ticket's Implementation Notes).
- `_yield_update` needs strictly higher priority and has no id tie-break, so equal priority displaces nobody. Owner kept this (#1093 7891135926).
- Same empty tile: movers are routed in ascending id and the first claims it.

## SimQ attribution
Arm roots on the ubuntu host: `/data/vboxuser/r3a-control-2` (base c06874b56), `/data/vboxuser/r3a-r3a-arm-2` (base 75ec9efbd), 137 of 137 cells OK each, sealed. Full table: `attribution.tsv`.
Same end state in 60 of 137 cells, identical pillars in 71. 145 of 891 rows differ; 29 move beyond tolerance.
The first arm check stopped at 135 != 137 because it counted `rows_w*.jsonl`, which omits the two pilot cells. CHECK2 reads `cell.json` and passed for both arms.

## Held, not re-pinned
- swamp_border COGNITION and sandbox_2000t COGNITION: events 2 to 3.
- simq_routing_42_500t ECONOMY: median on the anchor.
- urban_456_500t PROGRESSION: spread 0.06 to 1.32, one of 143 known reds.
- frontier_marches_456 WORLD, hero_guild_42_1000t INFORMATION, sandbox_1000t and unit_faction_1000t ECONOMY, simq_routing_42_500t COMBAT, unit_faction_123_200t NARRATIVE, urban_123_500t NARRATIVE: within tolerance between arms.
- Rows off the anchor in both arms or in CONTROL only are drift already on main. Cell 3 and the at_the_line list are unchanged.
- The three pinned keys do not vary with the RNG offset; their repeats are one observation, not nine confirmations.
