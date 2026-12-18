---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES
date: 2026-12-18
tags: []
---

# Plan v5: item 6 stage R2, one declared food-taboo list read by the diet check

Parent: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES. v5 answers the v4 design review (NEEDS_CHANGES, sha 6394eca6; /mnt/data2/rpg-measure/drafts/rpg-planner-item6-r2-v4-design-review.md): F2 matcher table + body facts, F3 culture seam, F4 test (g) replaced, F5 scope and unresolved faction ids, F6 world-hash and cache wording. Assumption stated: the faction record is the STAND-IN culture carrier for M1 (rpg-planner's recommendation; it goes to the owner via the lead; if the owner wants a CultureDefinition, only `culture_taboos_of` changes). v3 (sha 13680e72) was superseded by owner decision #1093 7835337051 (replaces 7835305636): "R2 becomes ONE declared food-taboo list, read generically by the diet check: no people branch, no keeps_coin_and_trades read. The species declares the default (own_species, which replaces eats_own_kind, plus anything biological); a culture adds to it (own_faction for people cultures); a body's list = species list + culture list." Kept: the conflict-combat.md:405 rewrite and a divergence entry, and the gate run with the predation-by-pair spy, where an extinction OR any people-on-people PREDATION pair is a STOP. Wording above is rpg-planner's relay; the owner comment is the source. From main d7d6e8243; local commit 4336ae755 (v3 code, unrun, unpushed) is the base to rework, not to run.

## DESIGN

### One body-facts record and one taboo table (F2)
New neutral module `src/core/food_taboos.py` (core, no engine or content imports):
- `BodyFacts` (frozen dataclass): `species: str`, `faction: str`. Built once per call site from a body. A later relation (e.g. `own_family`) adds a fact field here and one table row; no call site changes.
- `TABOO_MATCHERS: Mapping[str, Callable[[BodyFacts, BodyFacts], bool]]`, the ONE relation table: `own_species` (same species), `own_faction` (same faction). `FOOD_TABOOS = tuple(TABOO_MATCHERS)`: the closed vocabulary IS the table's keys, so the vocabulary and the reader cannot drift. The schema validator imports `FOOD_TABOOS` (checked by `import_contracts`).
- `refuses(taboos: frozenset[str], eater: BodyFacts, body: BodyFacts) -> bool`: loops the eater's taboos and asks the table. No kind or faction name appears in it.
Scope of the vocabulary (stated in the field description and the Bible): BODY-relation taboos only. Item-class food taboos (a culture that will not eat raw meat) belong in `kind_can_eat_item` (`appraisal.py:85-93`) and are OUT OF SCOPE. Burial, grief, looting of one's own and combat targeting are different verbs: they get their own declared lists later (e.g. `loot_taboos`), and no reader borrows `food_taboos` for them.

### Field shape and data
`food_taboos: tuple[str, ...]`, validated against `FOOD_TABOOS`, on `SpeciesDefinition` (schema DEFAULT `["own_species"]`, no species YAML line; `[]` means may eat its own; none does yet) and on `FactionDefinition` (default `[]`). `eats_own_kind` is deleted from the schema. Static content, typed, no durable entity state, no checkpoint field (review F1: PASS).

### The culture seam, isolated (F3)
No culture content catalogue and no per-body culture exists (`CultureState` is region-level floats). ASSUMPTION for M1: the faction record is the STAND-IN culture carrier (precedent: `hazard_immunities`). Isolation: ONE function `culture_taboos_of(body) -> frozenset[str]` is the only place that says where the culture list comes from (today: the catalogue faction record of the body's resolved faction id). Everything else reads the matched facts. A later `CultureDefinition` changes that function and moves YAML lines only. The field description on `FactionDefinition.food_taboos` and divergence 2.277 label it "STAND-IN for a culture list" with a tripwire naming the future `CultureDefinition`. Stated consequences: one list per faction (multi-species factions share it); a faction change (`IdentityUpdate.faction_set`) swaps the list at once.
`body_taboos(body) = species_taboos(body) | culture_taboos_of(body)`; cached per catalogue INSTANCE (a `WeakKeyDictionary` keyed by the catalogue object, so a test that swaps or re-initialises the catalogue never reads a stale list; pinned by a test).

### One faction resolver (F5 iii)
`own_faction` is matched on the faction id from the SAME resolver `faction_hostile` uses (`EntityIdentityResolver().resolve(body).faction_id`, with its `get_faction_id_str` fallback), for both eater and body. The deleted veto read `get_faction_id_str` while the verdict read the resolver; that split is not carried forward.

### Unresolved faction ids (F5 ii)
A body may resolve to `neutral` (fallback, `common_species: []`) or a legacy enum name that is not a catalogue faction id. Rule: the investigation table (below) decides; the default plan is an EXPLICIT, tested default: a catalogue miss yields `[]` (no faction taboo) with a once-per-id logged warning, and `neutral` declares `own_faction` if the table shows two different people species resolving to it. If the table shows no gate-world body resolves to an uncatalogued id, the alternative is fail-loud at compile; the choice and its test go in investigation.md before code.

### The three consumers, all on one check
`appraisal.can_eat(eater, other)` = other alive and diet fits and not `refuses(body_taboos(eater), facts(eater), facts(other))`; `can_eat_kind` is the carcass-key twin (species fact only: a carcass key carries the dead KIND).
1. `hostility.relation()`: the `species_of ==` branch and the same-faction veto are deleted; a taboo makes `can_eat` false, so appraisal yields NONE. No people branch, no trait read, no `keeps_coin_and_trades` anywhere in the decision path.
2. `known_places._usable_carcass`: the `dead_kind == species` test becomes the carcass-key check (`own_species` only).
3. `tactical_rest.eat_at_corpse_in_place_update`: full check when the dead record exists; an unknown body keeps today's behaviour (limit; follow-up todo ee36bafbb). The reflex's shape (P1 bad case) is untouched; only its predicate changes.
`is_wild_creature` stays (decision 47). Asymmetry: if a faction later declares `own_species` while a species declares `[]`, the relation is asymmetric; the early exit checks both directions, so it stays correct (named in the docs).

### Early exit (cost)
In `relation()`, after `faction_hostile` and BEFORE `appraise`: NONE when neither side can eat the other. Answer-preserving (review F6: `appraise` can only return PREDATION via `can_eat(entity, other)` and THREATENING/WARY via `can_eat(other, entity)`), names no kind, keeps today's cost. Tick time measured before/after in the gate run (not an optimisation; #715 7277753834 holds).

### Determinism, fingerprint, hash (F6)
Static content, closed set, frozenset union, no RNG or ordering. Species default is a schema default: no species YAML change. The factions.yaml edit moves the CATALOGUE fingerprint (raw YAML). The compiled t0 `state_hash` (StateFingerprinter) is expected NOT to move (no state field added): only `catalog_fingerprint` and trajectories move. Both are kit checks.

### Investigation table (first step, before code; feeds data and tests)
Every faction id a body can resolve to in each gate world (catalogue ids, `neutral`, legacy enum names), with its member species, per-id: which pairs of resolved bodies could hunt each other under v5 (diet fits, taboos allow). The trait `keeps_coin_and_trades` may be used here ONLY as a one-off authoring aid to propose which factions are people cultures; neither code nor a standing test reads it (F4).

## Behaviour and bars (F5: every new pair listed)
- Today's veto covers EVERY same-faction pair by string equality. After v5 it holds only where a faction declares `own_faction`. NEW same-faction predation is therefore possible wherever a faction declares none and diet fits: in `wild_beast_pack` wolf on spider, spider on wolf, troll on wolf and troll on spider (decided by power bands, `can_overcome`), and any other faction the table shows. The plan and divergence 2.277 LIST every new pair from the investigation table; ALL go to rpg-designer before merge.
- Bodies that resolve to `neutral` or an uncatalogued id lose protection unless the table's decision above covers them.
- Same species: NONE for every species (all default `own_species`). People factions declare `own_faction` (reviewed pinned list, see tests): two bodies of one people faction never prey on each other.
- Bars (owner 7835337051 plus rpg-designer): predation reported by kind pair; extinction OR ANY people-on-people PREDATION pair in a gate world is a STOP.
- Known limits: `own_faction` is not applied to carcass keys (kind only; follow-up todo closes it); a taboo refusal is a bare NONE in the trace, so the gate-run predation-by-pair spy is the detector (the cognition-milestone trace work should record the refusal cause).

## Files
src/core/food_taboos.py (new: BodyFacts, TABOO_MATCHERS, FOOD_TABOOS, refuses), src/content/schema.py (SpeciesDefinition.food_taboos, FactionDefinition.food_taboos, validator; `eats_own_kind` removed), data/content/social/factions.yaml (people factions: `food_taboos: ["own_faction"]`), src/engine/appraisal.py, hostility.py, known_places.py, tactical_rest.py, tests, docs (`03_economic_laws.md:90`, `conflict-combat.md:82/:405`, `survival-needs.md:602`, divergence 2.107 and 2.277 reworded, parity COMB-372 reworded), `registries/mechanisms.yaml` only if the changed-code advisory flags it.

## Tests
- Schema: default `["own_species"]`, closed vocabulary rejects unknown, `[]` accepted; faction default `[]`.
- `body_taboos` / `culture_taboos_of`: species + culture union, closed set, one seam function.
- Pins: (a) hungry troll beside a same-faction wolf: PREDATION (wild_beast_pack declares none); (b) two hungry people-kinds of one people faction, can-eat true by diet: NONE both ways; (c) two hungry trolls: NONE; (d) scavenger beside its own kind's corpse: none at known_places and tactical_rest; (e) species with `food_taboos: []` (test fixture) eats its own and the effects on `attack_allowed` and `is_feeding_kill` are pinned; (f) a human beside a same-faction elf stays NONE; (g) a PINNED, reviewed list of factions that declare `own_faction` (authoring intent: "people cultures"); a change is a visible deliberate edit; no trait read; plus a test that a catalogue miss takes the stated default and logs once; (g2) the taboo cache is per catalogue instance (swap a catalogue, no stale list); (g3) a table-driven test that adding a matcher row extends `FOOD_TABOOS` and is accepted by the validator; (h) the unknown-body split pin; (i) the early exit: a same-species pair runs the perception gate at most once.
- Kit (one script, per rpg-planner): touched-domain pytest incl @slow mechanic_scenarios, tests/tools, tests/unit/combat, mypy (fresh MYPY_CACHE_DIR, versions vs uv.lock), code-health, import_contracts, tests/architecture; gate-world before/after (main vs head): hash, tick time, predation by kind pair, t0 state_hash unchanged, catalog_fingerprint moves, hunger rows (#715 6999193768). Host slot asked first.

## Out of scope
A new culture catalogue (Q1), any species with an empty taboo list, cannibal culture beyond the declared list, unknown-body unification (todo filed), drift-home pull, U-14/U-15 (allowlisted, ee36bafbb).

## Questions
Q1 (answered by review F3, owner via the lead pending): faction as the stand-in culture carrier for M1; this plan assumes yes.
Q2. If the investigation table shows no gate-world body resolves to an uncatalogued faction id, is fail-loud at compile preferred over the logged default? Default stays the logged `[]` until told.
