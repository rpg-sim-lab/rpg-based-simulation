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

# Plan v2 (final): people cultures declare a taboo on eating any people

Replaces v1 (sha af4eabb0). Answers the merged notes of rpg-planner (architecture review NEEDS_CHANGES, designer APPROVED_WITH_NOTES): notes 1-6 are marked N1-N6 below. Owner #1093 7859255892. Builds on R2 (#1170, head ac3431867); code starts only after the design summary reaches the lead and after #1170 merges, then this branch is rebased onto main. No code, no host job in this stage.

## DESIGN

### Commit order (N1)
Commit A (content only): the trait `person`. Commit B (behaviour): the taboo, the fact, the readers, the factions, tests and docs. The kit measures both heads against the #1170 head.

### The person property (N1)
New trait `person` in `data/content/foundation/traits.yaml` ("A kind of people: a body that, by culture, may be protected from being eaten (item 6, owner #1093 7859255892)"), added to `natural_traits` of exactly human, goblin, orc, elf, dwarf and lizardfolk. `serves.py` and `keeps_coin_and_trades` are untouched; nothing reads `keeps_coin_and_trades` for the taboo, in the matcher or in the fact filler (#1093 7835337051). Content test: `person` is in `natural_traits` of exactly those six kinds and no other catalogued species; and the set is NOT derived from keeps_coin_and_trades (the test names both sets, so a later divergence shows).
Hash note: a trait in `natural_traits` flows into merged entity traits (`resolver.py:507`, `_merge_trait_ids`), so commit A alone may move the t0 state hash or the trajectory hash even though no reader exists. The kit reports t0 and trajectory hashes for head A against the #1170 head per cell BEFORE the behaviour commit. A move is a finding with its cause (the trait merge), not a reason to go back.

### Matcher and fact
`TABOO_MATCHERS["any_people"] = lambda eater, body: body.people is True` (reads only the body fact; the eater's culture declaring it is the eater-side condition). `TABOO_NEEDS["any_people"] = frozenset({"people"})`. `BodyFacts` gains `people: Optional[bool] = None`; `_ALL_FACTS` follows from `dataclasses.fields`. Unknown matches nothing.

### One constructor for kind-only facts (N2)
`kind_facts(species_id) -> BodyFacts` in `src/engine/appraisal.py` fills `species` and `people` (`people` from `person in species.natural_traits`, memoised per species id in `_TabooCache.people` on the catalogue instance; unknown species: both None). EVERY site that builds a kind-only BodyFacts calls it, so none can leave `people=None`:
- `facts(body)`: `replace(kind_facts(species_of(body)), faction=source_identity(body)[0] or None)`;
- `refuses_body_kind` (:184): `kind_facts(body_kind)`;
- `species_pair` (:159): both sides via `kind_facts`;
- the no-faction branch of `_culture_refuses` (:170): both sides via `kind_facts`.
Reason (found by the architecture review): with v1's wording the last two branches left `people=None`, so a culture declaring `any_people` WITHOUT `own_faction` would refuse nothing on the no-faction branch. A unit case builds exactly that culture (a test-catalogue faction with `food_taboos: ["any_people"]` only) and asserts `can_eat` False for a person body and True for a non-person body, through `can_eat` (no faction resolve is needed: `needs_fact(taboos, "faction")` is False).
`species_pair` stays the memo of the SPECIES list only; `any_people` lives on the culture, so it is not held there (the species-declared alternative was rejected in v1: it contradicts #1093 7835337051). Cost: one extra dict lookup per kind; the tick bar is measured.

### Content (N1, N3)
After commit A, commit B edits `factions.yaml`: the 12 factions that declare `own_faction` also declare `["own_faction", "any_people"]` (hero_guild, town_council, goblin_warband, merchant_league, bandit_company, forest_wardens, orc_clan, dwarven_mine_clan, moon_cult, arcane_circle, swamp_tribe, dragon_cult). Not declared: neutral, wild_beast_pack, undead_remnants, spirit_court, wild_fauna. Content test: the `any_people` set equals the `own_faction` set. Schema descriptions of both `food_taboos` fields name the people case ("any_people: a body whose kind is a person; a people culture declares it"). Dragonkin and spirit (N3): the literal reading is intended (body list = species list plus culture list): a dragonkin in dragon_cult does not eat people. The kit reports dragonkin, and spirit if it eats, hunger and deaths per cell next to orc and human; a starvation rise is a finding, not a STOP.

### Closed behaviour (written precisely; N4b)
`can_eat(a, b)` is False when a's culture declares `any_people` and b's kind is a person, whatever the factions. In `relation()` (hostility.py:82-84) the order is: faction_hostile first, then the `can_eat` early exit to NONE, then appraisal. Consequences for two people of different declaring cultures:
1. No PREDATION, no WARY, no THREATENING (both `can_eat` false).
2. The faction verdict is untouched. `faction_hostile` (`is_hostile_compat`, faction.py:187): label `enemy` is hostile at any range; label `threat` only within 5 tiles or when combat-engaged; `intruder` only when intruding or engaged. RANGE RISK: two people of hostile factions whose label is `threat` and who are more than 5 tiles apart were not FACTION_HOSTILE, so before this change they could still be WARY (one could eat the other and cannot overcome it): the subject kept distance at WARY_DISTANCE (`tactical_avoid.py:78`). After it they are NONE at range and become FACTION_HOSTILE only inside 5 tiles. So hostile people out of range lose the WARY KEEP_DISTANCE avoidance at WARY_DISTANCE; this is a real behaviour loss for hostile pairs, not only a cannibalism fix. The kit counts it (see Kit).
3. `attack_allowed` (hostility.py:103): where the faction verdict is False, a pair of declaring people no longer has the PREDATION permission, in either direction (the prey's right to strike back included); `recently_fought` still permits. So an attack between declaring people needs the faction verdict or a recent hit.
4. `is_feeding_kill` is never true for a person-on-person kill by declaring cultures (PREDATION is impossible), so such kills count toward trauma (ENV-07; cross-reference ch05).
5. Wild pairs and one-sided pairs keep the other direction: a wolf still preys on a person.
Per culture (N4a): a person in a culture that does not declare `any_people` (a data choice; none intended) may eat people; no validator forbids a cannibal or outcast culture (N5).
Scavenge path: `_usable_carcass` selection uses `refuses_body_kind`, which now fills `people` from the carcass kind, so `any_people` holds at selection and in place; the own_faction and unknown-kind halves stay in TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND.

### Docs (N4)
- NEW divergence 2.278 (citing #1093 7859255892; rationale class Intentional Gameplay Change; Verification: the new test file), stating (a) the taboo is per culture, so a person in a culture that does not declare it may eat people; (b) between people of different declaring cultures: no WARY or THREATENING, no PREDATION right in attack_allowed where the faction verdict is False (the prey's right to strike back included), `is_feeding_kill` never true, so such kills count toward trauma (ENV-07, cross-ref ch05); plus the range note above and the dragonkin/spirit reading.
- 2.277 gets ONE line: "see 2.278".
- NEW parity row COMB-373 in `docs/parity_ledger/combat_movement.yaml` (status verified, priority P1, so a test_path is not required but given: `tests/unit/engine/test_food_taboos_read_by_the_diet_check.py`); COMB-372 is not rewritten.
- ch03 (economic laws, the 03:90 eating rule), conflict-combat world rule, survival-needs world rule: one sentence each; schema descriptions (above); `registries/mechanisms.yaml` entry text for the tactical-decision mechanism (scope pin 426 unchanged: no new src file).

## Files (about 12)
`src/core/food_taboos.py`, `src/engine/appraisal.py`, `src/content/schema.py`, `data/content/foundation/traits.yaml`, `data/content/living/species.yaml`, `data/content/social/factions.yaml`, two test files plus a content test, divergences, parity ledger, ch03 and two world rules, mechanisms.yaml.

## Kit (BEHAVIOUR tier; N6)
Base = #1170 head ac3431867. Two heads: A (trait only) and B (behaviour). Worlds crowded_frontier, frontier_living_world, urban_political; seed 42; 7200 ticks; tick repeats as in kit v5. Reports:
1. t0 and trajectory hashes per cell for A and for B vs base (A's move, if any, explained by the trait merge).
2. "orc_clan eats merchant_league in crowded_frontier" reads 0 at B (quoted in the PR body; base 185).
3. Per world, people pairs moving from WARY or THREATENING to NONE, split into hostile and non-hostile factions (by `faction_hostile` at the same positions): the HOSTILE list must be EMPTY at B; if not empty, it is the range risk made visible and a finding to the planner, not shipped silently.
4. FACTION_HOSTILE counts per people pair at both arms (equal expected).
5. Avoid and flee counts (KEEP_DISTANCE, FLEE_THREAT, AVOID_HOSTILE) driven by WARY and THREATENING, per world at both arms.
6. Regional trauma deltas per region (person-on-person kills now count).
7. Hunger rows per day; predation by kind pair (no people-on-people pair); orc, human, dragonkin and spirit hunger and deaths per cell; extinction lines.
8. SimQ k0 on the anchors (#1123); touched @slow (`-m "not extra_slow"`) in unit/engine, content, content_semantics, core, combat, observability, tools, mechanic_scenarios, integration, tests/architecture, listed in the PR body (#1093 7709730784); tick median ratio <= 1.03.
9. The q100 faction table is re-read for people bodies in non-declaring factions (neutral included); the list goes in the PR body (N5).

## Out of scope
Scavenge own_faction and unknown-kind gaps; fighting between people factions; burial, looting lists; a CultureDefinition record; a validator rule forbidding non-declaring people cultures.

## Addendum (rulings)

Final: no v3. Source: rpg-planner's addendum after the architecture re-review (APPROVED_WITH_NOTES) and the designer's ruling. Where it differs from the text above, THIS section wins.

1. **Range (replaces the "RANGE RISK" paragraph in Closed behaviour, item 2).** There is no movement loss for threat-labelled pairs: beyond 5 tiles WARY never moved anyone, because KEEP_DISTANCE acts at <=5 and FLEE at <=4, which is the FACTION_HOSTILE band anyway. Beyond 5 tiles only a belief input is lost (`engagement_candidates.py:45`, `danger` from THREATENING/WARY). Intruder-labelled pairs DO lose WARY/THREATENING avoidance. There is no faction-label WARY fallback in `relation()`. Divergence 2.278 carries this wording verbatim: "Fear at range between people of hostile factions came only from predation and ends with the any_people taboo. Enemy-labelled pairs are unchanged (hostile at any range). Threat-labelled pairs keep their in-range behaviour (FACTION_HOSTILE inside 5 tiles, where all avoidance acts anyway); beyond 5 tiles only a belief input is lost (engagement_candidates). Intruder-labelled pairs lose WARY avoidance, because intrusion is not yet modelled. Range fear by faction is deferred to the P5 lead-in (#1093 7836541049)."
2. **Kit item 3 is replaced.** The "HOSTILE list must be empty" check is dropped. Instead: a split of people pairs by projection label (enemy / threat / intruder / none) times distance band (<=5, >5), plus KEEP_DISTANCE and FLEE_THREAT counts per label, base vs head. Also report human, orc and goblin deaths per cell. If intruder-labelled people pairs had KEEP_DISTANCE or FLEE_THREAT at base, the counts go in the PR body (rpg-planner takes them to the lead as an owner item); if none, the sentence stays as a stated limit in 2.278. The label is read with the same projection service `faction_hostile` uses, at the same positions.
3. **Person property: option (y).** `src/ai/goals/kind_group.py::is_person` stays on `keeps_coin_and_trades` (owner line D43) and is not edited. `is_people_kind` reads the new `person` trait only. A pinned test asserts `is_person` (over every catalogued species) and the `person` trait give the same species set; an edit to either trait alone fails it. That test is the tripwire; rpg-planner files the unify follow-up. This adds to the v2 content test (`person` on exactly the six kinds).
4. **Trait description, neutral:** "a kind of people (owner #1093 7859255892)". This replaces the longer description in "The person property".

Order unchanged: code starts when #1170 merges (rpg-planner says when); commit A (trait), then commit B, then one BEHAVIOUR kit ask with both heads.

## Amendment 2: the taboo applies where a body takes the item (rpg-planner ruling on q112; written 2026-12-20, before code)

**Found (q112, probe FIFO trace):** a declaring-culture body loots `raw_meat` from a people corpse (CORPSE transfer) and later eats it as carried food. The item records no origin, so no diet-time check can apply. The same route leaks `own_faction` on the base.

**Loot path (inspected):** `InteractionPhase` points a body whose navigation target holds a corpse at that corpse; `src/engine/interaction.py` (completion) builds the one CORPSE transfer with `items = list(corpse.items)`; `src/core/conservation.py` CORPSE branch accepts it and removes the whole corpse. `LootAction` (`src/actions/loot.py`) has no importer.

**Changes**
1. `src/engine/interaction.py`, corpse branch only: the items the taker may take are `corpse.items`, minus `RAW_MEAT_ITEM` (`src/engine/carcass.py`) when `dead = state.entities.get(corpse.original_entity_id)` is known and `appraisal.refuses_body(taker, dead)`. That is the food-taboo check already used by `eat_at_corpse_in_place_update` (the `food_taboos` table; no new relation, no new record). The filtered list is used for both the capacity check and the intent. When nothing is left to take and the corpse holds no coin, no intent is made and the interaction is reset.
2. `src/core/conservation.py`, CORPSE branch: the corpse keeps every stack whose item id the transfer did not take. Something kept: `corpse_update` (kept stacks, `gold=0`), else `corpse_remove` as today. No taboo knowledge in core. A transfer that takes everything is unchanged.
3. Docs in the same change: ch03 3.2 and ch04 food taboos (looting a people corpse), divergence 2.278, parity COMB-373.

**Tests** (unit/engine)
- A declaring looter at a people corpse takes the other items and the coin, not the meat; the corpse stays with its meat and no coin; no MEAT_DECAYED record.
- The same looter, corpse holding only meat and no coin: no transfer, corpse unchanged.
- A non-declaring looter takes everything; the corpse is removed.
- A declaring looter at a non-people corpse (different faction) takes everything, meat included.
- A declaring looter at an own-faction non-people corpse does not take the meat (`own_faction`, the base leak).

**Proof:** t0 hashes equal; the next behaviour run's probe reads 0 people-meat meals by declaring cultures (carried and direct).

**Known limits (PR body)**
- Meat already carried, bought or given from a people corpse taken by a non-declaring body is not traced.
- A corpse's stacks mix its body meat and meat it was carrying: a people corpse's carried animal meat is refused too, and a non-people corpse's carried people meat is takeable.
- A corpse whose dead entity is no longer in state is taken whole (the same fail-open as eating in place).

### Amendment 2b (required change, rpg-planner): no stuck loop on a refused corpse

**What sends a body to a corpse (inspected):** (i) the food carcass objective, gated by `known_places._usable_carcass`, which already refuses by the carcass key's kind (`refuses_body_kind`, unknown kind refused); (ii) `eat_at_corpse_in_place_update`, which already skips `refuses_body`; (iii) `InteractionPhase` (`pipeline_phases/interactions.py`): ambient, it starts an interaction on whatever corpse lies at the body's navigation target, however that target was set (a pursuit, a walk). Only (iii) is unfiltered; no loot goal exists.

**Change:** one helper in `src/engine/carcass.py`, `takeable_items(taker, state, corpse)` (the filter of change 1), used by both change 1 and `InteractionPhase`. A corpse with no takeable item and no coin is not picked: no interaction starts on it. The tile lookup returns one corpse per position, so when that one is skipped, any other corpse at the same position that has something takeable is picked (highest id), so a refused corpse cannot hide a lootable one.

**Decay clock:** the kept corpse is `replace(corpse, items=kept, gold=0)`, so `decay_tick` is unchanged; `world_dynamics` records MEAT_DECAYED with the kept meat when it leaves. A loot on the decay tick is the `readded` case of `economy._without_decay_of_looted_bodies` (no record that tick, recorded when it leaves).

**Added tests**
- A declaring body whose navigation target holds only a people corpse with only meat gets no interaction target from `InteractionPhase`, over several ticks, and its update is otherwise unchanged (it goes on to its next goal). `known_place_of` does not offer it that carcass as food.
- Two corpses on one tile, the mapped one refused: the other is picked.
- A kept-meat corpse keeps its `decay_tick`, is removed at it, and writes one MEAT_DECAYED with the kept quantity; loot on the decay tick writes none that tick and one when it leaves.

### Amendment 2c (rpg-designer accepted the per-corpse-kind rule, no item-origin record; rpg-planner)

- The `meat_yield` refinement is skipped; the plain per-kind rule stands. Limits names it: "possible later: refuse only up to the kind's meat_yield".
- PR body lists the eat paths the taboo covers: eating in place (`eat_at_corpse_in_place_update`, `refuses_body`, before `corpse_meal`), scavenge selection (`known_places._usable_carcass`, `refuses_body_kind`; `corpse_meal` itself checks diet only, so the choice of carcass is the guard) and looting (new).
- A test pins that a person kind of a declaring culture refuses a people carcass key with no faction on the scavenge path (an existing test is reused if it asserts exactly that). If it does not refuse, that is a fourth leak and is reported before any limit is written.
- The next behaviour kit (post-fix head; the diag kit runs the pre-fix head) counts raw_meat refused at loot per world and whether those looters later reach the starving line, read beside the meal-source section.
