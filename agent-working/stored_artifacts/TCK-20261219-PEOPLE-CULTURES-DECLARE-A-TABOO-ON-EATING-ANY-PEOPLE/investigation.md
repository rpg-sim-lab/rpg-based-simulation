---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE
date: 2026-12-19
tags: []
---

# Investigation

Written at plan stage (before code), 2026-12-19; nothing was run on the host. Reads: `src/core/food_taboos.py`, `src/engine/appraisal.py` (R2 head ac3431867), `src/engine/serves.py`, `data/content/living/species.yaml`, `data/content/foundation/traits.yaml`, `data/content/social/factions.yaml`, `src/content/schema.py`.

## Evidence for the ticket
q100 out_v5 section F (R2, kit v5): orc eats human in crowded_frontier, same_faction False, people_on_people True, 185 PREDATION evaluations in 7200 ticks, identical at main and R2. own_faction cannot stop it (orc_clan vs merchant_league).

## Candidate people properties
- `keeps_coin_and_trades`: on human, goblin, orc, elf, dwarf, lizardfolk (species.yaml lines 17, 77, 138, 169, 198, 278). Read in code only by `serves.keeps_coin` (serves.py:27) and the inn admission (service_admission.py). Described in traits.yaml as owner decision 43, coin, wage, trade.
- `humanoid` + `tool_user`: the same six species; neither says "person".
- Non-people with similar bodies: dragonkin (flying, fire_aligned, magic_sensitive), spirit, undead, troll: none carries keeps_coin_and_trades.
- Traits are merged into entity traits by the resolver (resolver.py:248, 507): adding a trait is not a no-op for entity state.

## Reader paths touched
`facts(body)` (appraisal.py:143) builds BodyFacts; `refuses_body_kind` builds the kind-only facts for carcass keys (known_places `_usable_carcass`); `species_pair` (appraisal.py:148) is a per-kind-pair memo of the SPECIES list only; `_culture_refuses` resolves the faction only when a taboo in the list needs it (`needs_fact`). With `any_people` in a culture list alongside `own_faction`, the faction still resolves for people cultures (unchanged cost); `people` needs no resolve, only a species lookup memoised per species id.

## Factions
12 factions carry own_faction; 5 do not (neutral, wild_beast_pack, undead_remnants, spirit_court, wild_fauna). Mixed lists: bandit_company (human, goblin, orc), moon_cult, dragon_cult (human, dragonkin, orc), forest_wardens, arcane_circle (spirit), hero_guild (human, elf, dwarf).

## Risks
1. Hash movement is expected (orc-on-human stops) and must be reported per cell. 2. The taboo also removes WARY and THREATENING between declaring people cultures (can_eat both ways false), a wider change than predation; the kit counts relations by pair to show it. 3. Orc hunger: if orcs in crowded_frontier relied on human prey, starvation may rise. 4. Coupling to the coin trait (above).

## Not checked (stated)
No run, no spy counts for which people pairs exist beyond q100 section F; faction placement of people kinds in non-declaring factions is a kit check, not yet known.

## v2 additions (merged review notes)
- Hostility order in `relation()` (hostility.py:82-84): faction verdict, then the `can_eat` early exit, then appraisal. `is_hostile_compat` (faction.py:187): `enemy` hostile at any range; `threat` only within 5 tiles or engaged; `intruder` only when intruding or engaged. So a hostile `threat` pair beyond 5 tiles was reached only through appraisal (WARY/THREATENING); the taboo removes that path. Measured by the kit, not yet known.
- `attack_allowed` grants PREDATION permission both ways; with no PREDATION between declaring people only the faction verdict or `recently_fought` permits an attack.
- `is_feeding_kill` needs PREDATION, so person kills of declaring cultures count toward trauma (ENV-07).
- Kind-only BodyFacts are built at four sites (facts, refuses_body_kind, species_pair, the no-faction branch of `_culture_refuses`); one constructor `kind_facts` serves all.
- Next free ids: divergence 2.278 and parity row COMB-373 (origin/main last: 2.276, COMB-371; R2 holds 2.277 and COMB-372).
- Property: `person` replaces the keeps_coin_and_trades recommendation of v1 (designer Q1; #1093 7835337051 forbids the borrow even in a filler).
