---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS
artifact_type: investigation
date: 2026-12-29
tags: [social, cooperation]
---

# Investigation

Read, not run. Code read at 916d939015 (`rpg-trust-has-one-scale`) and 7da1a26fe1 (`rpg-memory-clean-up`). Line numbers are of the first; find code by symbol.

## 1. Every record about one other creature

"Decides" means that a choice or an outcome changes with the value.

| Record (owner `SocialComponent` unless named) | Live writers | Readers that decide | Limit today | Verdict |
|---|---|---|---|---|
| `trust_history` | `cooperation/phase.py:243-278` (abandoned), betrayal in `appraisal.py` via `engine/domain/combat_actions.py`, campaign importer | through `src/core/trust.py`: agreed task, contract scorer, appraisal, recruitment cost, groups, tactical, party composition, cooperation services and providers, grief | none | card `trust` |
| `bonds[].sentiment` | combat (5 places), betrayal, `contracts.py:206-230`, birth | same regard readers; `mate_gate.py:32-33`; heir (`lifecycle.py:194-207`); `appraisal.py:42-80` | none | card `feeling` |
| `bonds[].familiarity` | combat, contracts, birth | bond synergy `combat.py:145` (above 0.5); heir | none | card `familiarity` |
| `bonds[].role` | the ±0.8 rule in `process_update` | `party_composition.py:148-155` | none | card `role` |
| `bonds[].last_interaction_tick` | betrayal and birth only | heir tie-break | none | becomes card `renewed_tick` |
| `grudge_history` | combat, cooperation (abandoned) | `perceived_neighbours.py:73`, `engine/cognition.py:68`, `decide.py:388`, `cooperation/evaluators.py:138-154`, `providers.py` | none | card `grudge` |
| `combat_loss_counts` | combat, when the body is killed or defeated | `combat_engagement/service.py:37` (3 or more: AVOID) | none | card `defeats` |
| `nemesis_ids` | **none live**: `check_nemesis_promotion` has no caller | `perceived_neighbours.py:69` (+500), `engine/cognition.py:67` (x2), `party_composition.py`, `adventure/generator.py:153` | none | card `sworn_enemy`; needs a writer (section 3) |
| `rejection_count` | `core_actions.py:244,317,392,498,566` | `appraisal.py:126` (recruitment fatigue) | none, never falls | card `refusals`; the ticket does not name it, but it is about one creature and has no limit |
| `familiarity_history` | **none live** | **none**: `fam` (`evaluators.py:141`) is assigned and never used; `PartnerCandidate.relationship_score` is never read | none | goes, with both reads |
| `debt_history`, `fear_history`, `salience_history`, `betrayal_records` | none live, or no reader | none | none | gone already: clean-up step 7 |
| `cognition.relationships` private records | none | none | - | gone already: clean-up |
| `betrayal_count` | betrayal | `appraisal.py` gate | one number | stays: about the holder's past, not one creature |
| `cognition.memory.combat.opponent_stats` | combat engagement phase | `power_judgement.py:103`, `combat_engagement/phase.py:381` | 8 | stays: the strength estimate, 3c |
| `strategic.beliefs`, combat risk | `combat_engagement/phase.py:353-409` | `cooperation/evaluators.py:26`, `detour.py:130` | own | stays: strength, 3c |
| `memory.dangers` | perception | danger rules | 4, 300 ticks | stays: a danger now, not a relation |
| `last_attacker_id`, `last_hit_*`, `fight_record.opponents` | combat | combat | - | stays: the present fight |
| `ask_again_at` | cooperation | cooperation | 64, 1 day | stays: a timer |
| contracts, agreed tasks, marriages, `lifecycle` parent ids | their own | their own | - | stay: agreements and facts, not opinions |
| campaign `relationship_scores`, `NemesisRelation` | campaign export | importer | - | stay: file records between episodes |
| C4 `BodyBelief` (planned, limit 12) | - | - | - | not built; becomes this card |

`last_offer_tick` has writers and no reader. It is about no creature and is reported only.

## 2. Readers that do not decide
- State hash: `canonical_strata.social_canonical_dict:71-92`.
- Replay fingerprint: `replay/fingerprint.py:117` writes the **number** of bonds.
- API: `state_presenter.py:246` sends the trust map. The frontend reads `entity.social_bonds` (`InspectPanel.tsx:1211`, `types/api.ts:207`), which is never sent: dead UI, not touched.
- Observability: `extraction/social.py`, `shapers/social.py:112-135` through `known_ids` and `trust_in`; `social_memory_created` fires for a new id in `known_ids`.
- `domains/faction/sentiment.py` reads the *update*, not the store. It does not change while `SocialUpdate.bond_updates` keeps its shape.
- Campaign export: `campaigns/social_memory.py:454` copies the trust map. The importer writes the store directly at :533, a second writer.
- `certification/scenarios.py:233-247` sets up a `SocialBond`.

## 3. Findings that shape the plan
1. **Trust, feeling and grudge are three numbers, not one.** A blow moves the feeling and the grudge, not trust. Regard reads the feeling first and trust only when there is no bond; the partner evaluator takes the larger of the two and then subtracts the grudge. Merging them would change decisions, so the card keeps all three.
2. **"No bond" and "no trust value" both mean something.** `feeling` and `trust` must therefore be able to be absent, not 0.
3. **`process_update` has no tick** (`SocialPatch.apply`, `patches.py:661`). Only betrayal and birth set one. The right moment for fading needs one on every write; every writer has the tick at hand.
4. **Sworn enemy has four readers and no writer.** The ticket allows no such record. Either it gets a writer, and then behaviour changes after long feuds, or the four reads go.
5. **Marriage is never proposed** by any goal, so a spouse mark would have no live source. Mates must both feel 0.8 or more, so their cards rank high without one.
6. **No telling between creatures exists**, so "how sure and from whom" would have no writer and no reader.
7. The importer's sum is `moved(stored, score)`: exactly what `process_update` does with `trust_delta`. It can use the one write door with bit-equal results.
8. The names of the old records stand in 74 test files (34 use `builder.social(...)`, 31 build a `SocialBond`). That is the largest cost of this ticket.

## 4. Where the card meets the two branches

| Place | Trust branch | Clean-up branch | The card |
|---|---|---|---|
| `relationships.py` `process_update` | uses `moved`, `stored_trust` | step 7 drops debt, fear, salience, places, records, `prune_low_salience` | rewritten once, after both |
| `update_models/social.py`, `builder.py` `.social` | - | step 7 drops their deltas and keywords | further keywords go |
| `canonical_strata.py`, `checkpoint.py` | - | scheme v6 | scheme v7 |
| `checkpoint_schema.py` | - | `REMOVED_FIELDS`, `REMOVED_CLASSES`, `_reader_of`; its comment foresees "a converter in `set_state`" for this card | adds that converter |
| `lifecycle.py`, `engine/cognition.py`, `combat_engagement/*` | - | nearby removals | readers use the card |
| `src/core/trust.py` and its static guard | new | - | functions read the card; the guard grows |

Clean-up steps 6-7 are not built at 7da1a26fe1. **This ticket starts after step 7 is in the base.** Otherwise the card would have to move or drop those shells itself.

## 5. What was not checked
No test, no import of `src`, no measurement. Not known: how many creatures a body knows in the daily worlds, and how often a grudge reaches 3.0. Both are read in the before arm (test plan, section 6).
