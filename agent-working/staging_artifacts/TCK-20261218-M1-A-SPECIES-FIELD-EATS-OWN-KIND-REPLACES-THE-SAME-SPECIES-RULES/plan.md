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

# Plan v4: item 6 stage R2, one declared food-taboo list read by the diet check

Parent: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES. Supersedes v3 (sha 13680e72, approved) because of owner decision #1093 7835337051 (replaces 7835305636): "R2 becomes ONE declared food-taboo list, read generically by the diet check: no people branch, no keeps_coin_and_trades read. The species declares the default (own_species, which replaces eats_own_kind, plus anything biological); a culture adds to it (own_faction for people cultures); a body's list = species list + culture list." Kept: the conflict-combat.md:405 rewrite and a divergence entry, and the gate run with the predation-by-pair spy, where an extinction OR any people-on-people PREDATION pair is a STOP. Wording above is rpg-planner's relay; the owner comment is the source. From main d7d6e8243; local commit 4336ae755 (v3 code, unrun, unpushed) is the base to rework, not to run.

## DESIGN

### Field shape and closed value set
`food_taboos: tuple[str, ...]`, a closed vocabulary `FOOD_TABOOS = ("own_species", "own_faction")` (a validator rejects anything else, like `HOME_RANGE_BANDS`). Meaning: a taboo forbids eating (as prey or as carcass) a body that matches the described relation to the eater.
- `own_species`: the body is of the eater's species.
- `own_faction`: the body is of the eater's faction.
Adding a taboo later (e.g. `own_family`) is a vocabulary change, not a code branch per kind.

### Where the data lives and how a body resolves it
- **Species** (`SpeciesDefinition.food_taboos`, `src/content/schema.py`): schema DEFAULT `["own_species"]`, so no species YAML line is written and every species keeps today's rule. A species that may eat its own declares `food_taboos: []`. None does yet. This replaces v3's `eats_own_kind` (the bool is deleted from the schema and docs).
- **Culture:** a finding that shapes this plan. There is NO culture content catalogue and no per-body culture today. The code's "culture" is region-level `CultureState` axes (fatalism, hero_veneration, ... `src/domains/culture/model.py`), a different thing: derived floats per region, not content. The one content record a body already resolves per pair in the decision path is its FACTION (`source_identity(entity)` / `get_faction_id_str`, used by `hostility.py` today). So v4 puts the culture-level list on `FactionDefinition.food_taboos` (default `[]`) and calls the faction record the carrier of the body's culture for this purpose. People factions declare `["own_faction"]` in `data/content/social/factions.yaml`. This is the open question for rpg-planner and rpg-designer (Q1): if "culture" must be its own catalogue record (new `CultureDefinition`, a faction or world naming its culture), say so and v5 adds that record and its resolution path; the generic reader below would not change, only where the culture list comes from.
- **Body's list** = species list + faction list (union, closed vocabulary), resolved by one function `food_taboos_of(species_id, faction_id) -> frozenset[str]`, cached per (species, faction) pair, both read from the catalogue through `get_kind_properties`-style accessor (same catalogue instance as the diet check, so one decision never reads two catalogues).
- Which factions declare `own_faction`: derived, not named in code. Investigation step 1: table of every faction in every gate world with its species and whether any member species carries `keeps_coin_and_trades`; the data edit sets `own_faction` on exactly those people factions. A TEST (not decision-path code) asserts every faction listing a `keeps_coin_and_trades` species in `common_species` declares `own_faction`, so a new people faction cannot be forgotten. The decision path reads no trait.

### The three consumers, all on one check
One predicate in the diet gate, `appraisal.py`:
- `refuses_body(eater_species, eater_faction, body_species, body_faction) -> bool`: true when `own_species` is in the eater's taboos and the species match, or `own_faction` is in them and the factions match.
- `can_eat(eater, other)` (living) = alive and diet fits and not `refuses_body`; `can_eat_kind` is the carcass-key twin.
1. `hostility.relation()`: the `species_of ==` branch AND the same-faction PREDATION veto are both deleted; a taboo makes `can_eat` false both ways, so appraisal yields NONE for PREDATION, WARY and THREATENING alike (same-species pair or same-faction people pair). No people branch, no trait read.
2. `known_places._usable_carcass`: the `dead_kind == species` test becomes the carcass-key check. A carcass key carries only the dead KIND, so `own_species` applies and `own_faction` cannot (limit stated below).
3. `tactical_rest.eat_at_corpse_in_place_update`: uses the full check when the dead entity record exists (kind and faction known); an unknown body keeps today's behaviour (limit and follow-up todo already filed, ee36bafbb).
`is_wild_creature` stays as it is (decision 47, keyed on the faction alignment bucket): v3's re-key row is DROPPED, since nothing reads the people trait any more.

### Early exit (cost)
In `relation()`, after `faction_hostile` and BEFORE `appraise`: return NONE when neither side can eat the other (both `can_eat` calls). Same answer for those pairs, names no kind, and keeps today's cost: same-species and same-faction people pairs do not run the perception gate a second time. Tick time measured before/after in the gate run and reported (not an optimisation; #715 7277753834 holds).

### Determinism and fingerprint
Static content, a closed set, a frozenset lookup, no ordering or randomness. Species default is a schema default, so no species YAML changes and the species part of the catalogue fingerprint (hashes raw YAML, `repository.py:561-570`) does not move. The factions.yaml edit DOES move the catalogue fingerprint (expected, stated up front, verified in the kit); gate-world content fingerprints move with it, gate-world TRAJECTORIES move only where a same-faction non-people pair meets with can-eat true (troll/wolf in `wild_beast_pack`).

## Behaviour and bars
- Same species: NONE for every species (all default `own_species`). Same faction: NONE between two bodies of a people faction; PREDATION allowed between same-faction bodies of a faction that declares no `own_faction` (wild_beast_pack: troll on wolf, new ecology; a divergence entry).
- Bars (owner 7835337051 plus rpg-designer): predation by kind pair reported; any new pair (troll->wolf) to rpg-designer before merge; an extinction OR ANY people-on-people PREDATION pair in a gate world is a STOP.
- Known limit: `own_faction` is not applied to carcass keys (kind only). A same-faction, other-species people corpse could be scavenged by a people-kind (e.g. an elf's corpse by a human) when the dead record is gone or at the known_places level. The follow-up todo (corpse records its body kind) closes it; stated as a limits line (divergence 2.277) and pinned.

## Files
src/content/schema.py (SpeciesDefinition.food_taboos, FactionDefinition.food_taboos, FOOD_TABOOS validator; `eats_own_kind` removed), data/content/social/factions.yaml (people factions: `food_taboos: ["own_faction"]`), src/engine/appraisal.py, hostility.py, known_places.py, tactical_rest.py, tests, docs (`03_economic_laws.md:90`, `conflict-combat.md:82/:405`, `survival-needs.md:602`, divergence 2.107 and 2.277 reworded, parity COMB-372 reworded), `registries/mechanisms.yaml` only if the changed-code advisory flags it.

## Tests
- Schema: default `["own_species"]`, closed vocabulary rejects unknown, `[]` accepted; faction default `[]`.
- `food_taboos_of`: species + faction union, cached, closed set.
- Pins: (a) hungry troll beside a same-faction wolf: PREDATION (wild_beast_pack declares none); (b) two hungry people-kinds of one people faction, can-eat true by diet: NONE both ways; (c) two hungry trolls: NONE; (d) scavenger beside its own kind's corpse: none at known_places and tactical_rest; (e) species with `food_taboos: []` (test fixture) eats its own and the effects on `attack_allowed` and `is_feeding_kill` are pinned; (f) a human beside a same-faction elf stays NONE; (g) data test: every faction listing a `keeps_coin_and_trades` species declares `own_faction`; (h) the unknown-body split pin; (i) the early exit: a same-species pair runs the perception gate at most once.
- Kit (one script, per rpg-planner): touched-domain pytest incl @slow mechanic_scenarios, tests/tools, tests/unit/combat, mypy (fresh MYPY_CACHE_DIR, versions vs uv.lock), code-health, import_contracts, tests/architecture; gate-world before/after (main vs head): hash, tick time, predation by kind pair, hunger rows (#715 6999193768). Host slot asked first.

## Out of scope
A new culture catalogue (Q1), any species with an empty taboo list, cannibal culture beyond the declared list, unknown-body unification (todo filed), drift-home pull, U-14/U-15 (allowlisted, ee36bafbb).

## Questions
Q1. Is the FACTION record the right carrier for the culture-level list, given there is no culture content catalogue today? If not, a `CultureDefinition` plus the way a body resolves its culture is a bigger design (v5).
Q2. A people faction listing no member trait: data edit confined to people factions, derived by the investigation table; fine?
