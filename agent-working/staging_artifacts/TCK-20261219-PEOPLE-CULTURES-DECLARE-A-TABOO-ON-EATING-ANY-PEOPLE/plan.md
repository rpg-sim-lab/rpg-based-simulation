---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE
date: 2026-12-19
tags: []
---

# Plan v1: people cultures declare a taboo on eating any people

Owner #1093 7859255892. Builds on R2 (#1170, head ac3431867, unmerged): this branch starts from that head and is rebased onto main after #1170 merges. PLAN STAGE ONLY: no code, no host job. Design-review trigger: `BodyFacts` gains a field (architecture-reviewer + rpg-designer; summary to the lead before code, #1093 7799831239).

## DESIGN

### The taboo id and matcher
New row in `TABOO_MATCHERS` (`src/core/food_taboos.py`): `any_people`, `lambda eater, body: body.people is True`. It reads ONLY the body fact `people`; the eater side is not read, because the taboo is declared by the eater's culture, so its presence in the eater's list IS the eater-side condition. `TABOO_NEEDS["any_people"] = frozenset({"people"})`. The existing key-equality test and the "matcher reads only its declared needs" test cover the new row with no edit except the new field joining the `_ALL_FACTS` grid (built from `dataclasses.fields(BodyFacts)`, so it follows automatically). Unknown (`None`) matches nothing, like every fact.

### The declared people property: reuse `keeps_coin_and_trades`, recommended (decision for the designer)
Options checked:
1. `keeps_coin_and_trades` (traits.yaml:18; owner decision 43). Declared on exactly human, goblin, orc, elf, dwarf, lizardfolk. `src/engine/serves.py` already reads it as "money, wages and trade are people-only rules" and names the kinds people. The set equals `humanoid` + `tool_user` on the species today, so nothing existing separates the candidates. Already declared, zero content edits to species, no catalogue-fingerprint move from species.
2. A new trait `person` on the same six: one more content row, and a trait flows through the resolver into merged entity traits (`resolver.py:507`), which may move state hashes for reasons unrelated to this change.
3. A new species field `is_person: bool`: cleanest name, but a schema field with one reader, and a second place to keep in step with (1).
4. `humanoid` / `tool_user`: describe anatomy and tools, not personhood (a dragonkin or a golem could be either); rejected.
Recommendation: (1). Risk stated: it ties the taboo to an economic trait, so a future coin-less people kind (a feral people) or a coin-using non-person would silently fall outside or inside the taboo. Mitigation: the single reader is one function `is_people_kind(species_id)` in `src/engine` (beside `serves.keeps_coin`), so a later rename to `person` changes one function and one content row. The designer decides between (1) and (2); the plan below works for either.
Note owner #1093 7835337051 said "no keeps_coin_and_trades read" for the R2 diet check: this plan does not read it in the diet check or matcher; the matcher reads a generic body fact `people`, and only the fact filler `is_people_kind` names the trait. If the designer reads that rule to forbid the trait even there, take option (2).

### BodyFacts gains `people: Optional[bool] = None`
`facts(body)` fills it from the body's species: `people=is_people_kind(species_of(body))`. `refuses_body_kind(eater, body_kind)` fills `BodyFacts(species=kind, people=is_people_kind(kind))`, because a carcass key carries a kind. Unknown species -> `None` (matches nothing). Lifetime: derived per call, never stored; the per-species answer is memoised in `_TabooCache.people: Dict[Optional[str], Optional[bool]]` on the catalogue instance (same lifetime and weak key as the other maps; a catalogue swap never reads a stale answer). `species_pair` is unchanged and holds only the species list: `any_people` is declared by a culture, not a species, so it is NOT part of the kind-pair memo (the pair memo holds `species_taboos_of(eater)`, and `people` of the body would not make the culture list kind-pure). Answer to the planner's question: species_pair cannot hold it while the taboo lives on the culture; if the designer instead puts `any_people` on the six people species' own `food_taboos`, `species_pair` holds it for free and the faction edits vanish, but that moves the declaration from the culture to the species and contradicts #1093 7835337051 ("a culture adds to it"); not recommended.

### Content
`data/content/social/factions.yaml`: the 12 factions that declare `own_faction` now declare `["own_faction", "any_people"]` (hero_guild, town_council, goblin_warband, merchant_league, bandit_company, forest_wardens, orc_clan, dwarven_mine_clan, moon_cult, arcane_circle, swamp_tribe, dragon_cult). Not declared: neutral, wild_beast_pack, undead_remnants, spirit_court, wild_fauna (not people cultures). Content test pins the set equal to the own_faction set. Edge: dragon_cult, moon_cult, forest_wardens and arcane_circle list non-people kinds (dragonkin, spirit) in `common_species`; a dragonkin in dragon_cult would inherit the culture's taboo and not eat people (the taboo is the culture's, the body fact is the victim's). Designer to confirm that reading (it is the owner's culture-adds-to-species rule applied literally).
Schema description for both `food_taboos` fields gains the `any_people` entry; `validate_taboos` accepts it through the table keys (no validator edit).

### What changes at run time (closed behaviour, written as in 2.277 C2)
`can_eat(a, b)` is False whenever a's culture declares `any_people` and b's species is a people kind, whatever the factions. The relation early exit then makes the pair NONE (not PREDATION, not WARY, not THREATENING) when neither side can eat the other: two people of different declaring cultures lose all three, not only predation. Pairs where only one side declares (e.g. a people body of a non-declaring faction, a wild-beast-pack troll or wolf vs a person) keep the other direction: a wolf can still prey on a person and the person still appraises the wolf; a person never appraises a wild body as food-for-the-wild-body differently than before. Combat, faction hostility and attack_allowed from faction verdicts are untouched: fighting between people factions is out of scope (#1093 7836541049).
Scavenge path: `_usable_carcass` selection already uses `refuses_body_kind`, so `any_people` holds at carcass selection and in place (it needs only the body KIND, unlike own_faction); the C1 limit (unknown carcass kind; `corpse_meal` checks diet only) stays and stays in TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND. The same fix therefore closes the people half of the scavenge gap but not the own_faction half or the unknown-kind half; out of scope as the ticket says.
Tripwire carried from R2: the second culture-list consumer splits `culture_of(body)` from `culture_taboos_of`; this change adds no second consumer.

## Files (8)
`src/core/food_taboos.py`, `src/engine/appraisal.py` (people fact, `is_people_kind`, cache map; ~25 lines), `src/content/schema.py` (descriptions), `data/content/social/factions.yaml`, `tests/unit/core/test_food_taboos_table.py`, `tests/unit/engine/test_food_taboos_read_by_the_diet_check.py`, docs (divergence 2.277 amended or new 2.278 per designer; ch03:90; conflict-combat; survival-needs; parity COMB-372 or new row), `registries/mechanisms.yaml` (entry text; scope pin 426 unchanged since no new src file).

## Behaviour and bars
BEHAVIOUR tier (#1093 7836193209). Kit = R2's kit v5 shape on the new head vs base = #1170 head (so the delta is this change alone; a second comparison vs main is not needed because R2 is gate-verified): tick ratio median <= 1.03; hashes per world per cell reported (expected to move where orc-on-human predation stops, crowded_frontier; other worlds reported either way); hunger rows per day; predation by kind pair (people-on-people must be empty, the STOP line); relation counts by (kind pair, relation) so the WARY/THREATENING losses between people are listed; extinction STOP lines (goblin already extinct at both arms); SimQ k0 on the anchors; @slow in touched domains (unit/engine, content, core, mechanic_scenarios, integration) listed in the PR body (#1093 7709730784). Expect the orc food source in crowded_frontier to shift: report hunger and deaths of orc and human per cell; an orc starvation increase is a finding to report, not hide.

## Out of scope
Scavenge own_faction gap; fighting between people factions; burial/looting lists; a CultureDefinition record.

## Questions for the designer
Q1 reuse `keeps_coin_and_trades` (rec) or new trait `person`; Q2 literal culture reading for dragonkin/spirit in people factions; Q3 divergence entry amended 2.277 or new 2.278; Q4 should a people-kind in a non-declaring faction (none placed today per the q100 faction table: to be re-checked in the kit) also be covered, e.g. by validation.
