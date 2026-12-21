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

## Behaviour-tier evidence (review R1, #1093 7836193209)
Read from the two sealed arms, CONTROL and R3A, 137 cells each. Outputs: `evidence/` (`r1.txt`, `r2.txt`). Scripts (`analyze_r1.py`, `analyze_r2.py`, `extract.py`): branch `evidence/r3a-behaviour-kit` at 45cb2ba1b13f2deb7c7b3432c1efdb958910527b, under `tools/rpg_measure/r3a_behaviour_kit/` with a `SHA256SUMS` (never merged, per owner rule #715 7207747219). Every cell is 200 to 2000 ticks, so every row falls in day 0 (ticks_per_day 2400).

**Hunger (substitute).** The four per-day hunger rows of the #715 rule come from a kernel-run probe (`hunger_spy`); the sealed cells hold events and state deltas only, so that table and its weakened body-days column cannot be rebuilt. The event-stream substitute, same day index and starving line, summed over 137 cells, CONTROL to R3A: starvation deaths 0 to 0; other deaths 837 to 833; starving-line crossings 7 to 3; weakened-line crossings 27 to 13; ledger starving-ticks 1131 to 424; meals 831 to 842; living at start 4004 to 4004. The crossings move only in `sandbox_world_seed42_2000t` offsets 3 to 6.

**Predation kind pairs.** Kills (killer to victim), CONTROL to R3A, total 698 to 689: human to human 509 to 506; human to goblin 70 to 67; goblin to human 29 to 28; human to small_plant_eater 28 to 32; orc to lizardfolk 3 to 5; wolf to small_plant_eater 1 to 2; unknown killer to small_plant_eater 10 to 3 (kinds the events do not name); the rest within 1. Corpse meals 52 to 59 by eater kind: human 36 to 46, wolf 3 to 4, unknown 13 to 9. The event does not name the corpse's kind, so a human eating a human corpse can be neither shown nor excluded.

**No new people-on-people pair appeared.** Every kill pair present in R3A is present in CONTROL, and no eater-kind pair is new.

**Gate worlds.** 77 of 137 cells end in a different state hash and 60 are the same, as intended because movement changed. crowded_frontier and frontier_living_world differ at seeds 42 and 123 and match at 456; 22 of 40 urban_political cells differ.

## Cause of each re-pin (review R2)
Normalized score = raw / max(tick // 4, last scored tick) (`quality_report.py`); the floor in a 200-tick cell is 50.
1. unit_selfmodel_pilot seed456 200t AGENCY 0.1506 to 0.42: CONTROL scored 13 events, raw 25, last scored tick 166 (25/166); R3A scored 9, raw 21, last scored tick 7 so the denominator falls to the floor 50 (21/50). R3A lacks `route_selected` and `action_executed` at ticks 145 (entity 16) and 166 (entity 15); the late navigation actions set the old denominator. Why R3A no longer produced them: cause not isolated.
2. unit_selfmodel_pilot seed123 200t NARRATIVE 0.3608 to 0.2083: R3A has one extra `quest_started` at tick 192 (entity 10); events 7 to 8, raw 35 to 40, last scored tick 97 to 192 (35/97 to 40/192). Why it starts that quest: cause not isolated.
3. swamp_border_world seed42 200t ECONOMY 0.2094 to 0.1466: R3A lacks one `resource_harvested` at tick 182 (entity 11); events 6 to 5, raw 40 to 28 (`harvest_active` 5 to 4, 12.0 each), denominator 191 in both (40/191 to 28/191). Why that harvest is missing: cause not isolated.
