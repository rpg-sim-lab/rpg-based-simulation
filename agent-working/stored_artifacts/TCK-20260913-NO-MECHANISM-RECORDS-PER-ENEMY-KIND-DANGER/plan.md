---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER
artifact: plan
date: 2026-12-22
tags: [cognition, combat]
---

# Plan v2: KindExperience (M1 item 2, PR3). Plan only, no code until GO.

Base: PR #1203 (`origin/rpg-m1-power-bands-callers`, 027644557), not merged. Build from main after it merges.
Spec: item 2 point 5 of `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md`; build order S3.
v2 takes `kind-experience-design-fit.md` (F1-F8) and `kind-experience-designer-answer.md` (both in the main checkout's handover drafts).

## 1. Records

Durable, in `src/core/self_model.py`, frozen:

    LearnedRating(aspect: str, subject: str, outcome: str, tick: int, level: str)
    KnowledgeModelComponent.learned: Mapping[str, LearnedRating]   # LAST field; key "danger.<species>"

Per fight, in `src/core/fight.py`, ends with the fight (F2):

    FightMove(subject: str, level_before: str, outcome: str)
    FightRecord.moves: tuple[FightMove, ...]                       # LAST field; omitted from the canonical form when empty

- M1 writes only `aspect="danger"`, `outcome` in {`killed`, `hurt_by`}. Everything in `learned` is experience; there is no source field.
- The common-knowledge fact is left as it is. `believed_danger_rank` returns the learned level if there is one, else the fact, else medium.
- `tick` is for inspection only. No rule compares it, because episodes restart at tick 0.
- `aspect` + `subject` is a neutral key. The one planned second reader is C5b's `judge_power`, for the same species danger. No writer is
  planned for place or hazard danger, and a reported (not experienced) rating would need a typed `source` first.
- Rejected: overwriting the `KnowledgeFact` (loses the prior, untyped `details`, and assimilation evicts the oldest of 10 facts).

## 2. Direction (designer's ruling B)

Own band = `band_of(true_power(self), band_cuts)`, without the wound term, and not `FightRecord.own_band` (that is the species power word).

| Decisive encounter | Move |
|---|---|
| kill | one level down, only while the level is at or above own band; floor `low` |
| loss | one level up, only while the level is at or below own band; cap `extreme` |

- One move per species per fight. **Loss wins:** a loss after a kill applies the loss rule to the move's `level_before`; a kill after a loss changes
  nothing; a repeat of the same outcome changes nothing.
- A decisive encounter that moves no level still writes the record (the latest outcome) and the fight's move.
- One rule for all kinds, people included (owner #715 7074277591).

## 3. What is decisive

One data value, `decisive_hp_fraction: 0.5`, in `data/content/strategy/power_settings.yaml`, separate from `NEAR_DEATH_HP_RATIO`. Both tests are strictly greater.

- **Loss:** `taken` summed over this fight's opponents of one species exceeds the fraction of the learner's max hp. Written on the tick it crosses.
- **Kill:** the dead body's update sets `alive_set False` with a terminal combat outcome this tick, and the learner's own `dealt` against that body in
  its open fight exceeds the fraction of the dead body's max hp. The finishing blow does not matter. A group kill may teach nobody (intended).
- **Projection:** the record in state lacks this tick's blows, so the writer first applies `_with_blow` over the routed blows, then tests. Without
  this, one-blow kills and first-tick crossings are missed.
- **Overkill (approved by rpg-planner, 2026-12-22; learning test only):** blow damage is not capped at the target's remaining hp, so a finishing blow on a half-dead body would
  count its whole damage and pass the half mark, against the designer's "finishing a half-dead body teaches nothing". The writer counts this tick's
  damage to a dying body as at most its hp at the start of the tick. The stored `dealt` and fight XP stay unchanged.
- **Healing (planner's question): accepted.** If the target healed during the fight, two bodies can each deal more than half its max hp. Each really
  did that damage, so both learn. No new state. The kit counts kills with two or more learners.
- Accepted losses of credit: the last blow was `fight_quiet_ticks` (40) or more earlier, or a hazard or starvation is what kills.
- An opponent with no species teaches nothing. A body that dies this tick learns nothing.

`species` is added to `FightBlow` and to `FightOpponent` (LAST field, after `taken`; omitted when None).

## 4. Single writer

A pure function in `src/engine/pipeline_phases/kind_experience.py`, called from `FightRecordPhase.resolve`. It reads the learner's own `true_power`
(it knows its own strength) and the level it holds for a species, through a new helper in `cognition/common_knowledge.py`; it judges no fight.

| Part | Change |
|---|---|
| typed update | `EntityUpdate.learned_set: tuple[LearnedMove(rating, level_before), ...]`; counted by `has_fight_bookkeeping` and `is_noop` |
| merge | concatenate; the last write per key wins |
| apply | `FightRecordPatch` writes `moves` on the record; `LearnedRatingPatch`, built after `SelfModelPatch`, writes `learned` and is its only writer |
| F1 | `SelfModelPatch.apply` always keeps the entity's current `knowledge.learned`; `lead_contradiction.py:203` and `knowledge_model.py:126` use `replace(current, ...)` |
| trust | `TrustBoundaryPhase.strip` clears `learned_set`. A worker's `self_model_bundle_set` is not stripped today; F1's patch rule stops it writing `learned` |
| events (F5) | `event_shapers._only_fight_bookkeeping` also clears `learned_set`, so a learner does not become eligible for `progression_plateau_detected` |
| checkpoint (F4) | three `FieldRule`s appended after the `fight_record` row: `learned` (yields BOTH `self_model.knowledge` and `cognition.subjective.knowledge`), `FightOpponent.species`, `FightRecord.moves` |
| digest | `learned`, `species` and `moves` omitted when empty: a body with no open fight and no experience hashes as before. No `PROOF_DIGEST_SCHEME` bump |
| replay | state only; re-derived from the same blows |
| access audit | declare `eu:learned_set` on the `fight_record` phase |
| presenter | `state_presenter.present_entity`: a shaped `learned_danger` list (species, level, outcome, tick) |
| bound | `learned` and `moves`: at most one entry per species |

No seam is added; `believed_danger_rank(entity, other)` changes inside (F8). The raw-reader source test does not scan `pipeline_phases` and is not edited.

## 5. Lifecycle

- Newborns and spawns: empty. Death: stays on the dead body and is read by nobody.
- Campaign survivors: `learned` is carried in `EntityCarryForward` and put back in `_base_body`.
- No staleness or decay in M1 (C5b).

## 6. Readers and reach

`believed_danger_rank` has one production caller, `judge_power` (KIND_BELIEF basis). Posture, the outmatched check, hunting and target order are untouched.

KIND_BELIEF is not rare for people's opponents or for people. The planner's probe of the #1203 head (frontier_living_world, seed 42; one cell, not
run by me) logged 266 fight decisions against a human target: 165 OBSERVED, 100 KIND_BELIEF, 1 FOUGHT. So a learned rating about humans changes real
decisions, and every small-wits kind always uses it.

**Expected effect:** a body that wins easily gets bolder toward strangers of that kind, people included, down to one band below its own. Ruling B is a
partial brake only: a band-1 body can learn `low` and keep it as it grows. If the kit shows a problem, the next step is keying by species plus visible
role (KNOW-04), not in M1.

## 7. Departures from the spec text (accepted; the spec is amended in the same PR)

- The loss is summed over all opponents of the species, not "to it", one member.
- One move per species per fight, not one per encounter. A long melee is one fight, and its old damage counts.
- Kernel spec item 2 point 5 and the KNOW-04 amendment take the designer's wording: "a kill in which it dealt more than half the other's health" and
  "toward what happened, no further than one band from its own".

## 8. The eviction ticket

No dependency. TCK-20261201-...-EVICTED-THE-SAME-TICK is about the capped `opponent_stats`. An evicted model falls back to KIND_BELIEF, which now
includes experience.

## 9. What the September scope still holds

`CapabilityContext.enemy_data` and `_ENEMY_DANGER` are gone on the #1203 branch (checked by grep). `region_data` and `_REGION_DANGER` remain and are not
this ticket. So the September AC about `enemy_data` is void; the design decision it asked for is the kernel spec. New acceptance criteria:

1. A decisive encounter writes one typed record through the apply path, on both executor routes.
2. The judgement of a KIND_BELIEF observer changes by that record, and a body with none judges as before.
3. Kit counts B1, B2 and B3 are 0.
4. Docs, parity and divergence updated in the same PR.

The planner closes the ticket, and the parent stays open.

## 10. Docs and measurement

- Bible ch04 13.6: `LearnedRating` as its second durable record, with thresholds and direction.
- Kernel spec item 2 point 5 and `knowledge-information.md` KNOW-04: the wording above; "experience outweighs" from MISSING to built; the owed
  revision scenario covered.
- `cognition_milestone_design.md` (C5b): it names `KnowledgeModelComponent.facts`; add that it reads through `believed_danger_rank`.
- `docs/cognition/capability_and_knowledge_contract.md`: check for text on the removed table.
- Parity: a new STRAT row, COMB-316 evidence. Divergence: next free 2.x, Intentional Gameplay Change. Register D-14: the fraction.
- `mechanisms.yaml`: rpg-planner's content; I report what moved. No new event (Q5).
- PR body line: a body that wins easily gets bolder toward strangers of that kind, people included.
- Measurement: the one standard BEHAVIOUR kit (#1093 7836193209): record hashes (expected to move), per-day hunger rows, predation pairs by kind,
  deaths by cause, SimQ k0, @slow in touched domains, tick wall time against the parent, and counts B1-B3. B2's recompute includes the learned level;
  B3 is recomputed from the logged blows against the level before the fight (a kill then a loss can go low to high between two writes).
- Designer's reports (disclosure, not gates): belief moves by observer kind, subject kind, direction and own band, plus kills that taught nobody;
  KIND_BELIEF postures against humans split by learned or common belief; kills per killer; fights started on a learned `low` that the starter lost.
  Mine: kills with two or more learners.
- Decision 76 floor is reported; under decision 96 balance is report-only; the extinction line and people-on-people predation still stop. Parent arm: main after #1203.

## Files

src: `core/self_model.py`, `core/fight.py`, `core/update_models/combat.py`, `core/updates.py`, `engine/combat.py`, `engine/patches.py`,
`engine/pipeline_phases/{fight_record,kind_experience (new),trust,lead_contradiction}.py`, `engine/checkpoint_fields.py`,
`engine/access_audit/declarations.py`, `cognition/common_knowledge.py`, `cognition/knowledge_model.py`, `observability/event_shapers.py`,
`content/power_settings.py` and its schema, `api/presenters/state_presenter.py`, `domains/campaigns/` (schema, orchestrator, survivor_rebuild).
data: `strategy/power_settings.yaml`.

Overlaps: `core/updates.py` (also #1206 and stage 8a). `core/state.py` is not touched. `judge_power`'s signature is unchanged.

## Order

1. Records, data, checkpoint rules, patches, merge, strip, the F1 and F5 fixes (no writer; hashes unchanged).
2. Species on the blow and record; the writer; the reader.
3. Presenter, campaign carry, docs, parity.
4. The kit.
