---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS
artifact_type: plan
date: 2026-12-29
tags: [social, cooperation]
---

# Implementation Plan

## Summary
`SocialComponent.cards` holds one typed `CreatureCard` for each known creature, at most 16. It replaces seven records: trust, familiarity, grudge, defeats, bonds, sworn enemies and refusals. One module reads the store (`src/core/creature_cards.py`); one function writes it (`RelationshipService.process_update`). Readers and tests move to the card's functions first, while the old storage is still there. Then the storage changes in one step.

Base: main with **both** `rpg-trust-has-one-scale` and all of `rpg-memory-clean-up` (its step 7 included). Find code by symbol; line numbers are of 916d939015. The table of all records, writers and readers, and the places where the two branches meet, are in `investigation.md` sections 1 and 4. The clean-up already deletes debt, fear, salience, betrayal records and the private cognition records.

## The card
In `src/core/models/social.py`, frozen and slotted; `SocialBond` goes:

```python
class CreatureCard:
    subject_id: int
    trust: Optional[float] = None      # -1..1; None = no stored value
    feeling: Optional[float] = None    # -1..1; the old bond sentiment; None = no bond
    familiarity: float = 0.0           # 0..1
    grudge: float = 0.0                # 0..5
    defeats: int = 0                   # times it beat me
    refusals: int = 0                  # the old rejection_count
    role: RelationshipRole = RelationshipRole.NEUTRAL
    family: bool = False
    sworn_enemy: bool = False
    renewed_tick: int = 0              # tick of the last stored change
```
`SocialComponent.cards: Dict[int, CreatureCard]` is the **last** field (the checkpoint accepts appended fields only).

**Read**, `src/core/creature_cards.py` (foundation layer):
```python
def card_of(social: SocialComponent, other_id: int) -> CreatureCard      # a stranger gives an empty card
def cards_of(social: SocialComponent) -> Iterable[CreatureCard]          # closed list of callers, see the fence
def keep_strongest(cards, limits: CardLimits, tick: int) -> Dict[int, CreatureCard]   # pure, used by the writer
```
`trust_in`, `trust_share_in`, `regard_in`, `regard_share_in` in `src/core/trust.py` keep their signatures and use `card_of`. `stored_trust` goes.

**`known_ids(holder)`** keeps its meaning, "has a stored trust value": the ids of cards with `trust is not None`, in store order. A card with only a grudge, a defeat, a refusal or a feeling is **not** in it, so `social_memory_created` fires exactly when it does today.

**Write**: `RelationshipService.process_update(social, update) -> SocialComponent`, same signature. The `SocialUpdate` deltas keep their shape, so writers and faction sentiment stay as they are.

**Limit**: `data/content/social/creature_card_settings.yaml`, one record: `cards_max: 16`, `protected_max: 12`, `fresh_ticks: 300` (the time a blow counts as recent in a fight). The writer passes them in; `src.core` reads no content. It is the same for every kind.

**Who goes when there are more than 16.** Keep the 16 highest by this key:
1. family or sworn enemy before others, at most the 12 strongest of them; the rest rank as ordinary cards;
2. a card renewed within the last 300 ticks before others;
3. strength: `max(|trust|, |feeling|, grudge / 5)`, absent = 0;
4. later `renewed_tick`;
5. lower id.

So no stranger pushes out close family or a sworn enemy, and the weakest goes first. Without the cap, three litters of a wolf would fill the store and it would never know another creature again. Without the 300 ticks, 16 old acquaintances would shut out every newcomer, and two attackers striking in turn would push each other out, so that neither grudge ever grew. The 5 is the grudge's own upper bound, moved to one named place beside the clamp.

**Fading (step 3, not built here) happens at read**, as the approved design says ("calculated when the card is read", no sweep). The card stores what it needs: the values as they stood at `renewed_tick`, and that tick. Then:
- step 3 adds the current tick and the subject's kind to `card_of` and to the trust functions, and so touches every caller once (about 18);
- a write first brings the old value up to date and then adds its delta;
- `keep_strongest` ranks the faded values;
- a renewal without a changed value (met, seen, heard of) is a new write; it is the one that needs "at most every 50 ticks", and that row comes with it.

Fading at write alone is rejected: a body that meets nobody would never forget. No unused tick argument is added now.

**Strength (3c)** later appends its fields to the card and one row in `FIELD_RULES`. Nothing is reserved now.

## What stays bit-equal while at most 16 are known
- trust: `moved(old or 0.0, delta)`; feeling: `max(-1, min(1, old + delta))`; familiarity 0..1; grudge 0..5; the counts; the ±0.8 role rule, only on a feeling change. Every threshold in every reader stays.
- `bond is None` becomes `feeling is None`; an update in `bond_updates` always sets a feeling, as it creates a bond today.
- The presenter's trust map, the fingerprint's bond number (cards with a feeling) and the campaign file.

Three things may differ, and are disclosed: the campaign import now cuts to 16; the order of facts for one body (store order; no decision reads it); the heir **only** when two scores are exactly equal, because `renewed_tick` is now set by every write.

## Steps
Each step is one worker run and leaves the branch green. pytest goes through the host queue.

### Step 1 - The settings row
**Files (8):** new `data/content/social/creature_card_settings.yaml`, `src/content/creature_card_settings.py`, `tests/unit/content/test_creature_card_settings.py`; `src/content/{schema,repository,matrix_settings}.py` (and `settings_schema.py` if the family needs it); `docs/mechanics/content_usage_matrix.md`.
**Change:** copy the pattern of `danger_settings` (loader on `warmed_catalog()`, own error class, no code default). Refuse `cards_max < 1`, `protected_max` outside 0..`cards_max` and `fresh_ticks < 0`. The row has a comment with its meaning and source.
**Do NOT touch:** other families.
**Verify:** the new test; `tests/unit/content`; `test_mechanism_registry_completeness_check.py`.

### Step 2 - The card type, the two read functions, the engine's and systems' readers
**Files (14):** `src/core/models/social.py`, new `src/core/creature_cards.py`, `src/core/trust.py`, `src/core/builder.py`, `src/engine/{combat,perceived_neighbours,cognition}.py`, `src/engine/decision/decide.py`, `src/systems/social_systems/{appraisal,party_composition}.py`, `src/systems/lifecycle_systems/lifecycle.py`, `src/world/mate_gate.py`, new `tests/unit/core/test_creature_cards.py`, `tests/unit/core/test_trust.py`.
**Change:** add `CreatureCard`, **not** the field `cards`. For now `card_of` and `cards_of` build the card from the old records (an adapter that step 9 deletes; it refuses a card with familiarity and no feeling, which the old records cannot hold). `builder.social(cards=[CreatureCard(...)])` is a new keyword that fills the old records.

| Reader | Becomes |
|---|---|
| `combat.py:145` synergy | loop over `cards_of(attacker.social)`, same `familiarity > 0.5`, same `break` |
| `perceived_neighbours.py:69,73`, `engine/cognition.py:67-68`, `decide.py:388` | `card_of(...).sworn_enemy`, `.grudge` |
| `appraisal.py:42-80`, `:126` | `card.feeling is None` for "no bond"; `card.refusals` |
| `party_composition._candidate_role_value` | sworn enemy first, then `card.role` |
| `mate_gate.py:32-33` | both feelings present and `>= FRIEND_SENTIMENT_THRESHOLD` |
| `lifecycle.py:194-207` heir | loop over cards with a feeling; same score and sort key |

**Do NOT touch:** thresholds, `process_update`, the order of branches.
**Verify:** `tests/unit/{core,combat,engine,social,world,progression}`; mypy; `lint-imports`.

### Step 3 - The domains' readers, the output readers, the dead reads, the fence
**Files (13):** `src/domains/cooperation/{evaluators,providers}.py`, `src/domains/combat_engagement/service.py`, `src/domains/adventure/generator.py`, `src/domains/campaigns/social_memory.py`, `src/api/presenters/state_presenter.py`, `src/replay/fingerprint.py`, `src/certification/scenarios.py`; `tests/static/test_trust_is_read_in_one_place.py` renamed to `test_creature_cards_are_read_in_one_place.py`; the four tests that build `PartnerCandidate` or name the dead reads.
**Change:**
- Delete `fam` (`evaluators.py:141`) and `PartnerCandidate.relationship_score`: nothing reads them.
- `service.py:37` reads `card.defeats`; `generator.py:153` reads `card.sworn_enemy`.
- Campaign export and presenter: `{i: trust_in(e, i) for i in known_ids(e)}`. Fingerprint: the number of cards with a feeling.
- The importer passes `trust_delta=record.relationship_scores` to `process_update` and loses its `dc_replace`: same arithmetic, and one writer less.
- The fence covers all old names and `cards` (test plan, section 2).

**Do NOT touch:** the shape of the campaign file and of the API; the frontend.
**Verify:** `tests/unit/{domains,social,observability,strategic}`, `tests/static`, API and campaign tests.

### Steps 4 to 8 - The tests stop naming the old records (three runs)
**Files:** the 74 test files. Runs: 4+5, 6+7, 8. A script of the worker may do the plain rewrites; it is not committed, and every changed file must load and is read in the diff. The groups: (4) `tests/helpers` and `tests/unit/social` first half; (5) second half; (6) `unit/{domains,strategic,ai,cognition,tactical}`; (7) `unit/{core,engine,combat,kernel,world,progression,observability,resource}`; (8) `integration`, `mechanic_scenarios`, `perf`, `refactor`, `simulation_quality`.
**Change:** setup by `.social(cards=[CreatureCard(...)])`; reads by `card_of(x.social, id)`. `make_hero` and `with_social` take `cards`. Expected numbers do **not** change. A test whose number must change stops the run and is reported.
**Do NOT touch:** `src/`; the tests of the hash, the checkpoint and `check_nemesis_promotion`.
**Verify:** the touched files; collected equals ran, and the same number of tests as before.

### Step 9 - The storage changes
**Files (15):** `src/core/models/social.py`, `src/core/creature_cards.py`, `src/core/trust.py`, `src/core/state.py` (re-exports), `src/core/update_models/social.py`, `src/core/builder.py`, `src/core/canonical_strata.py`, `src/systems/social_systems/relationships.py`, `src/engine/{checkpoint,checkpoint_schema,checkpoint_fields}.py`, `src/perf/benchmark_record.py`; tests `canonical_reference.py`, `test_proof_digest_contract.py`, new `tests/unit/engine/test_checkpoint_creature_cards.py`.
**Change:**
- `SocialComponent` loses the seven fields and gains `cards`. The adapter and the builder's old keywords go. `SocialUpdate.familiarity_delta` goes.
- `process_update` copies `cards` once, only if the update names a creature, and replaces each touched card. No limit yet.
- **Hash:** the seven keys become `cards: {str(id): {field: value}}`, sorted by id. `PROOF_DIGEST_SCHEME` and `HashScheme` go to **v7** (v6 is the clean-up's). A `_v6_form` in the contract test rebuilds the old keys and must give the v6 digest.
- **Old checkpoints:** the seven names join `REMOVED_FIELDS["src.core.models.social.SocialComponent"]`, and `SocialBond` joins `REMOVED_CLASSES`. New table `CONVERTERS: Dict[str, Callable]` in `checkpoint_schema.py`: `_reader_of.set_state` hands the removed values to the class's converter and sets what it returns. `_Discarded` keeps the raw values it is given, so that the converter can read an old bond by its **saved** field order; `_reader_of` knows only its own class, so the saved schema of `SocialBond` is passed to the converter too. The converter makes one card for every id found in any of the seven records; the bond's tick becomes `renewed_tick`. `FIELD_RULES` gets a row for `cards` without a fill, so a file that brings neither form is refused.
- Loading does not cut to 16: the body keeps what it held until its next social write. Old files know no family mark; a parent's feeling of 0.8 ranks high anyway.

**Do NOT touch:** combat, contracts, cooperation.
**Verify:** new and hash tests; `tests/unit/{engine,core,social,kernel}`; `golden/live_signals_v1.json` and `tests/architecture/state_digest_allowlist.yaml` (its row for `rejection_count` names an old path; the testing planner owns that file); then the **equality run** (test plan, section 6).

### Step 10 - The limit, family, the tick
**Files (13):** `relationships.py`, `creature_cards.py`, `update_models/social.py`, `builder.py`, `src/engine/combat.py`, `src/systems/social_systems/{appraisal,contracts}.py`, `src/domains/cooperation/phase.py`, `src/engine/domain/core_actions.py`; tests `test_creature_cards.py`, `test_relationships.py`, `test_births.py`, the fence file.
**Change:**
- `SocialUpdate.tick_set: Optional[int]` replaces `SocialBondUpdate.last_interaction_tick_set`; `merge` takes the larger. Every live writer that names a creature sets it, the campaign importer included; `process_update` refuses an update that names a creature and brings no tick. `process_update` stamps `renewed_tick` on each touched card.
- `SocialBondUpdate.family_set: bool = False`, set by the two birth writers in `builder.py`. The mark is never taken away.
- `process_update` ends with `keep_strongest(cards, limits, tick)` when there are more than the limit.

**Do NOT touch:** delta amounts. No spouse mark.
**Verify:** the unit tests of the test plan, section 1; equality run again, with `renewed_tick` and `family` projected out.

### Step 11 - Moved out
The writer of the sworn enemy mark is TCK-20261229-A-LONG-FEUD-MAKES-A-SWORN-ENEMY, its own PR right after this one: it changes behaviour, and this change must not. Here the mark is a field with its four readers and no live writer, as today; `check_nemesis_promotion` stays and writes nothing new.

### Step 12 - The scene
**Files (1-2):** new `tests/mechanic_scenarios/test_a_body_keeps_one_card_per_creature.py` (test plan, section 4).

### Step 13 - Docs, registries, measurement
**Files (about 12):** `docs/mechanics/07` §1-§3 (field table, limit, ranking, sworn enemy), `04` (bond wording near :997-1029, :1357, :1510), `05` (:412, :515, :589), `01` (:254-262); `docs/simulation/social_systems_contract.md`; `docs/simulation/domains/{social_memory_contract,adventure_contract}.md`; the hash scheme docs the clean-up lists for v6; `docs/engine/architecture.md:122`; mechanism registry mapping; `docs/guidelines/intentional_divergences.md` **2.335** (limit 16, heir tie; class `Bounded`; check the number again at merge). The parity ledger waits for the milestone.
**Verify:** `make knowledge-index-update`; frontmatter; mechanism registry check.

### As built, step 13
- The content usage matrix row for the settings still says it has no reader. Its text is a value in `src/content/matrix_settings.py`, and this step changes no code under `src/`.
- The mechanism registry check passes (112 mechanisms). No row was added or bound, and no count pin was touched.
- `docs/parity_ledger/` waits for the milestone.

### As built, step 12
- The control runs the same scene with the limit lifted (ruling for this run), not with the attacker kept from acting.
- The second case of the test plan (the same action as the base commit) is not in the scene: a worker run cannot run the base commit. The equality runs cover it.

### As built, step 10
- The settings row has a fourth value, `grudge_max` (5.0): the writer's clamp and the ranking read it, so the bound is not a number in the code.
- The writer reads the settings at each write. It cuts to the limit only on an update that names a creature, so a body loaded with more keeps them until then.
- `tick_set` is stamped on each card as it is written. `recalibrate_trust` and `process_outcome` have no live caller and take an optional `current_tick`; `check_nemesis_promotion` brings no tick, so its update is refused until the feud ticket gives it one. `SocialMemoryImporter.apply` takes `tick`; the orchestrator passes 0.
- With more family than `protected_max`, the weaker rest rank as ordinary cards and can go to a stranger. A child is safe only within the protected places.

### As built, step 9
- `check_nemesis_promotion` reads through `cards_of` and is on the fence's walk list.
- The old-checkpoint test writes the old shape with a stand-in `SocialBond` class and the old field list, instead of a fixture saved by the base commit (test plan, section 3): a worker run cannot run the base commit. The "16 after the next write" case comes with step 10.
- The fence reports a keyword of an old name only on calls that write a social record, so another record's own `rejection_count` is not reported.

### As built, steps 1 and 2
- The adapter's other direction is `records_from_cards` in `creature_cards.py`; `builder.social(cards=...)` refuses a card record named beside it, and a card with family, or with role or tick and no feeling.
- `cards_of` yields the creatures with a bond first, in that record's order. `known_ids` still reads the trust record, so its order does not change.
- `stored_trust` stays until step 9: the writer and `campaigns/orchestrator.py` call it.
- The trust fence lists `card_of` and `cards_of` from step 2 on.
- `CardLimits` and `keep_strongest` come with step 10. The loader returns `CreatureCardSettings` (same three fields).

### As built, step 3
- The fence reports reads of the old records, of `.social.cards`, and calls of `cards_of`. Its rule on keywords of the old names comes with step 9: until then the builder and the writer name them.
- The fence no longer skips `trust.py`; `known_ids` is on its list. `check_nemesis_promotion` is on the list too.
- The test name of the fence in `intentional_divergences.md` follows the rename.

## Performance
- A write copies one dict of at most 16 and makes one new card per touched creature. Today every social update copies eleven containers, several without a limit.
- With the number of bodies: memory grows linearly, at most 16 cards each. No new per-tick work; no sweep.
- A read is one dict lookup. The synergy loop in combat becomes at most 16 long.
- Measure tick time before and after at 500 creatures with the existing tool, in a host slot.

## Acceptance Criteria Map

| Criterion | Where |
|---|---|
| Same decisions after a blow, up to 16 known | steps 2, 3, 9, 10; equality runs; scene |
| No record without limit, writer, deciding reader | card fields; steps 3, 10; fence. Known gaps, stated in the PR: sworn enemy (next PR) and familiarity have readers but no live writer |
| Real kernel, two kinds, final result, control | step 12 |
| Values in data, no formula | step 1 |
| Every kind | the card and the limit are the same for all; no kind is named |
| Watch / Wrong if, SimQ line, daily batch | PR body: "Watch: bodies stop at 16 cards and mothers keep their children. Wrong if: a child or a sworn enemy is lost to a stranger." |

## Scope Guards
No fading, no strength, no telling, no spouse mark, no per-kind limit, no frontend change, no change of any threshold or delta. `opponent_stats`, `strategic.beliefs` and `memory.dangers` stay.

## Order with other open branches

| Branch | Shared files | Care |
|---|---|---|
| skills stack dbc7d40a0 | `engine/combat.py`, content registration files | step 10 edits the same `SocialUpdate` calls |
| own pace 6686a78b6 | content registration files | trivial, both add rows |
| birth talent 06a94db035 | `core/builder.py`, `core/state.py`, `engine/patches.py`, `world/births.py`, `checkpoint_fields.py`, `scenario_checkpoint.py`, content files | both add `FIELD_RULES` rows; keep both |
| tie rule a86ad36755 | `engine/decision/decide.py`, `content/schema.py` | one line in `decide.py` |

Best start: after these have merged. Steps 1-8 can start before, 9 and 10 not.

## Revert Path
Revert the PR: rows, code and scheme go together. Checkpoints saved with cards do not load in the old code, as with every scheme change.

## Decisions (rpg-planner, 2026-12-29)
1. **Sworn enemy:** the mark stays unwritten here. Chapter 07 already states the rule, so writing it is no new design, but it changes targets and party choices: own ticket, own PR.
2. **"How sure and from whom"** is left out until the telling step gives it a writer and a reader. The lead tells the owner, because the approved text lists it.
3. **State hash v7:** the approved card (#1093 8138663775) cannot come without it. The lead confirmed on 2026-12-29: 8026826158 limits the cuts of 12-24 only. Own PR, no other behaviour in it, and the body says that the hash moves and why.
4. **Refusals** go on the card; otherwise a record without a limit stays.
5. **Tests first**, in three runs.
6. **No row for the 50 ticks** until step 3 renews without a change.
7. **The dead keep their card** until they are pushed out.
8. **Design check of 2026-12-29 (FIT_WITH_NOTES):** its four changes are taken in: the cap on protected places, fresh by time and not by update, the converter's second schema, the tick refused at the writer.

## For the later steps
- Fading must say what a renewal does: with a half-life, bringing a value up to date and stamping it anew changes nothing. `role` and `defeats` need their rule too.
- The strength estimate (3c) joins the ranking, or a feared enemy seen in peace is dropped.
- Each appended field moves the hash scheme.

### After the two reviews of the finished code
- A creature met only in the change at hand loses a tie of strength. Without it, five equal attackers that strike in turn at a body with four free places pushed each other out and no grudge grew.
- Stated as limits in the law text: the dead keep their places; the weakest newcomer among many attackers is not remembered; what a campaign carries over is fresh for the first 300 ticks.
- `resolve_contract_outcome` must be given its tick. A test pins the fields of a card that enter the state hash.
- The matrix row now names its reader (the note under step 13 is settled).
