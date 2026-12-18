---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES
phase: open
date: 2026-12-19
tags: []
---

# Investigation (written at close, 2026-12-19, from the q100 kit output)

Evidence: `/mnt/data2/rpg-measure/food-taboos-r2/out_v5/` (kit v5, head f6e34db10, base d7d6e8243), exit 0, "failed steps: none".
Evidence label: executed (kit run on the host).

## Decision recorded
- One declared food-taboo list, read generically by the diet check (#1093 7835337051). Species declares the default (own_species); a culture adds to it (own_faction for people cultures); a body's list is species list plus culture list.
- The faction record stands in for a culture list behind `culture_taboos_of(...)` (#1093 7835620934).
- Neutral decision: `neutral`, wild_*, undead_remnants and spirit_court carry no culture list. rpg-designer accepted the two newly opened wild_beast_pack pairs (spider eats wolf, wolf eats spider), option (a).

## Faction-resolution table (q100, G)
Every placed body (38 / 55 / 30 across the three worlds, at t0 and at the last tick) resolves to a faction that is in the catalogue (`in_catalogue=True`); class `catalogued` for all. No uncatalogued faction id was seen, so the once-per-id WARNING path did not fire.

## is_wild_creature agreement (q100, G2)
Wild AND keeps_coin_and_trades: 0 bodies (0 disagree). wild with own_faction: 0. Pooled t0 rows: 101 people bodies (not wild, keeps_coin, own_faction), 16 wild (no keeps_coin, no own_faction), 6 neither (undead).

## Behaviour check
- Trajectory hash equal base vs head in crowded_frontier, frontier_living_world, urban_political (s42); t0 state_hash and canonical hash equal in all 9 cells; catalogue fingerprint moved as expected.
- relation_calls equal at both arms; predation kind pairs identical (1 / 4 / 0). Newly opened same-faction pairs: 0. spider↔wolf predation: 0 occurrences in this q100 run.
- Extinction STOP: goblin extinct at both arms (info: also at base).

## Cost
Tick median head/base 1.012 / 1.024 / 0.968 (bar 1.03). q96 1.039/1.079/1.029 and q97 1.048/1.064/1.059 missed; q98 profile found the species-level diet gate was ~45-55% of the delta; the species-pair memo (9773cf03) closed it. The pair-facts holder was tried and withdrawn (q98: -1.15% FLW, 0 UP).

## Known limits (also in divergence 2.277)
Unknown corpse eaten by tactical_rest, refused by known_places (todo filed); `faction_set` sets only the old enum; a taboo refusal is a bare NONE in the trace; an uncatalogued faction id gets an empty culture list plus a once-per-id WARNING.
