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

# Plan: KindExperience (M1 item 2, PR3). Plan only, no code until GO.

Base: PR #1203 (`origin/rpg-m1-power-bands-callers`, 027644557), not merged. Build from main after it merges.
Spec: item 2 point 5 of `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md`; build order S3.

## 1. Record

In `src/core/self_model.py`, frozen, typed:

    LearnedRating(aspect: str, subject: str, outcome: str, tick: int, level: str, prior_level: str)
    KnowledgeModelComponent.learned: Mapping[str, LearnedRating]   # key "danger.<species>", the common-knowledge fact's key

- M1 writes only `aspect="danger"`, `outcome` in {`killed`, `hurt_by`}. Provenance is the collection itself (everything in it is experience).
- `level` is the belief after the move, so nothing is rebuilt from history. `prior_level` is the belief before this fight's move: it lets a
  loss that follows a kill in the same fight replace that move, so one fight moves one species once.
- The common-knowledge fact is left as it is. `believed_danger_rank` returns the learned level if there is one, else the fact, else medium.
- Choice for design review: the spec's literal `KindExperience(species, outcome, tick)` plus the two levels, or the keyed shape above
  (recommended; same size of change, see section 7). Rejected: overwriting the `KnowledgeFact` (durable meaning in its `details` dict, and the prior is lost).

## 2. Direction (designer's call; recommendation A)

| Encounter | Move |
|---|---|
| I killed one | one level down, floor `low` |
| I lost more than the threshold of my max hp to it | one level up, cap `extreme` |
| Both in one fight | the loss wins: final level = `prior_level` + 1 |

- A (recommended): the fixed direction above. Matches "toward what happened, clamped".
- B: the same, but the target is relative to the observer's own band (a kill never takes the belief below own band - 1, a loss never above own band + 1).
  Closer to "what happened to me", but the species belief then depends on the observer's strength when it learned.
- Both in one fight, alternatives: net zero; or two moves in the order they happen.
- Who killed (recommended): every body that dealt damage to the dead one in its open fight, including the finishing tick. Alternative: the finishing blow only.
- A group kill and a kill of a worn body count the same. M1 keeps no record of how hard a win was.
- Several kills of one species in one fight move one level in total.
- A kill or loss at a clamp still writes the record (the belief is now experience).

## 3. What detects a decisive encounter

The existing `FightRecord` (`CombatComponent.fight_record`, `src/core/fight.py`) already holds, per opponent, damage dealt and taken in the open fight,
and its clock is the fight itself: it ends after `fight_quiet_ticks` (40) without a blow or when every opponent is dead or gone. Reused as it is.
No new window, no new clock.

- Add `species` to `FightBlow` and `FightOpponent` (copied at the first blow, like level and band; omitted from the canonical form when None).
  An opponent with no species teaches nothing (KNOW-04: unrecognised).
- **Loss:** the sum of `taken` over this fight's opponents of one species is strictly greater than `experience_loss_fraction` x max hp.
  Recorded on the tick it crosses, not at fight end. Data: `data/content/strategy/power_settings.yaml`, `experience_loss_fraction: 0.5`
  (separate from `NEAR_DEATH_HP_RATIO`). Healing in between is not subtracted.
- **Kill:** the dead body's update sets `alive_set False` with a terminal combat outcome this tick. A starvation or hazard death teaches nobody.
- "Already moved in this fight" is `record.tick >= fight_record.started_tick`.
- A body that dies this tick learns nothing.

## 4. Single writer

A pure function (new `src/engine/pipeline_phases/kind_experience.py`) called from `FightRecordPhase.resolve`, which already holds the routed blows,
the records and the dying bodies, and runs after every resolve site that emits blows.

| Part | Change |
|---|---|
| typed update | `EntityUpdate.learned_set: tuple[LearnedRating, ...]` (`src/core/updates.py`), counted by `is_noop` |
| merge | concatenate; applied in order, the last write per key wins |
| apply | `LearnedRatingPatch` (`src/engine/patches.py`), built after `SelfModelPatch`, so it writes onto the staged `self_model` and a whole-bundle replacement cannot drop it |
| replay | state only; re-derived from the same blows, so no replay event is added |
| worker codec | workers may not write it: `TrustBoundaryPhase.strip` clears `learned_set` |
| checkpoint | `FieldRule` defaults for `learned` (empty) and `FightOpponent.species` (None) in `checkpoint_fields.py` |
| digest | omitted while empty, so a body with no experience hashes as before; no `PROOF_DIGEST_SCHEME` bump (the `fight_record` precedent) |
| access audit | declare `eu:learned_set` on the `fight_record` phase |
| presenter | `state_presenter.present_entity`: a shaped `learned_danger` list (species, level, outcome, tick) |
| bound | one entry per species: at most the number of species in content |

## 5. Lifecycle

- Newborns and spawns: empty. They start from common knowledge only.
- Death: stays on the dead body and is read by nobody.
- Campaign survivors (recommended): carry `learned` in `EntityCarryForward` and put it back in `_base_body`, like learned skills. Alternative: not carried.
- No staleness or decay in M1 (C5b).

## 6. Readers

`believed_danger_rank` has one production caller, `judge_power` (the KIND_BELIEF basis). It changes inside the function, so `judge_power`, posture, the
outmatched check, hunting and target order are untouched. The other users are tests; the source test's allow-list stays as it is. No kind names in code.

**Reach, stated plainly:** only the KIND_BELIEF basis reads it. That is every judgement by a small-wits kind (wolf, spider, undead, troll, slime,
small_plant_eater), and, for other wits, a body it holds no opponent model of. A person who has watched a wolf reads the wolf's true band.

**Expected effect:** today equal bands mean "cannot overcome". After one kill of a medium kind the belief is `low`, so a band-1 body will take it on.
A wolf that kills a person will hunt people more readily; one badly hurt will stop. That is the item's intent and the thing to measure.

## 7. Coupling

Only fighting produces it in M1, and its only reader is the judgement (which hunting, flight and wariness share). As literally specified
(`KindExperience`, species to combat outcome) it serves that one use. The keyed `LearnedRating(aspect, subject, ...)` also fits: a place's danger
(KNOW-04 "places too"), a hazard, a trusted report (KNOW-02) and a later out-of-date rule (C5b), without a second store or a migration.
None of those is built here.

## 8. The eviction ticket

No dependency. TCK-20261201-...-EVICTED-THE-SAME-TICK is about the capped `opponent_stats`; this record is elsewhere and is not evicted.
An evicted model falls back to KIND_BELIEF, which now includes experience.

## 9. What the September scope still holds

`CapabilityContext.enemy_data` and `_ENEMY_DANGER` are gone on the #1203 branch (checked by grep). `region_data` and `_REGION_DANGER` remain and are not
this ticket. So the September AC about `enemy_data` is void; the design decision it asked for is the kernel spec. New acceptance criteria:

1. A decisive encounter writes one typed record through the apply path, on both executor routes.
2. The judgement of a KIND_BELIEF observer changes by that record, and a body with none judges as before.
3. Kit counts B1, B2 and B3 are 0.
4. Docs, parity and divergence updated in the same PR.

The planner closes the ticket, and the parent stays open.

## 10. Docs and measurement

- Bible ch04 13.6: name `LearnedRating` as its second durable record, with the thresholds and direction.
- `knowledge-information.md` KNOW-04: "experience outweighs" from MISSING to built, and the owed revision scenario covered.
- `docs/cognition/capability_and_knowledge_contract.md`: check for text on the removed table.
- Parity: a new STRAT row (next free id at write time), COMB-316 evidence. Divergence: next free 2.x, Intentional Gameplay Change.
- Deferred-tuning register D-14: the loss fraction.
- `mechanisms.yaml`: rpg-planner's content; I report what moved.
- Measurement: the one standard BEHAVIOUR kit (#1093 7836193209): record hashes (they are expected to move), per-day hunger rows, predation pairs
  by kind, deaths by cause, SimQ k0, @slow in touched domains, counts B1-B3 (B2's recompute includes the learned level; B3 is recomputed from the
  logged blows), and tick wall time against the parent (the power-seam perf flag is already open).
- Decision 76 floor (1 people death per seed per world, more deaths only) is reported; under decision 96 balance is report-only in M1, the pooled
  extinction line and people-on-people predation still stop (#1093 7883066824). Parent arm: main after #1203.

## Files

src: `core/self_model.py`, `core/fight.py`, `core/update_models/combat.py`, `core/updates.py`, `engine/combat.py`, `engine/patches.py`,
`engine/pipeline_phases/fight_record.py`, `engine/pipeline_phases/kind_experience.py` (new), `engine/pipeline_phases/trust.py`,
`engine/checkpoint_fields.py`, `engine/access_audit/declarations.py`, `cognition/common_knowledge.py`, `content/power_settings.py`, its schema,
`api/presenters/state_presenter.py`, `domains/campaigns/` (schema, orchestrator, survivor_rebuild). data: `strategy/power_settings.yaml`.

Overlaps: `core/updates.py` (also #1206 and stage 8a; my change is one field and its merge). `core/state.py` is **not** touched. Town defence reads
`judge_power`, whose signature and result do not change. #1206 currently conflicts with main.

## Order

1. Record, data, checkpoint rule, patch, merge, strip (no writer; hashes unchanged).
2. Species on the blow and record; the writer; the reader.
3. Presenter, campaign carry, docs, parity.
4. The kit.
