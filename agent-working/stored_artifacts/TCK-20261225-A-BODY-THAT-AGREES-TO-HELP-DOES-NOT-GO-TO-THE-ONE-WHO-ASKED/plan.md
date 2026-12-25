---
status: active
layer: world
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: open
date: 2026-12-25
tags: []
---

# Plan: a helper that agrees takes on the asker's task

Under SOC-05: the helper is never sent to the asker. Facts and lines: investigation.md. No code until scored brain PR 2 is merged.

## The record (for the design-fit review)

| question | proposal |
|---|---|
| what | the existing RECRUITMENT `ContractState` |
| owner | the asker (`source_id`); at acceptance the helper gets the same record, same id |
| added terms | `need` (the asking need's key), `place` (where its task is) |
| who settles | the source side only; every status change is written to both records in the same tick by one function |
| saved, loaded | already serialised and hashed with strategic state; nothing new |
| several on one body | one per pair; a helper holding several works for the oldest (accept tick, then id) |
| later users | escort and guide jobs, hired guards, hunting bands, paid work: all need "who am I working for, on what, where" |

### One record with two readers, compared

| | copy on both (proposed) | one record on the asker |
|---|---|---|
| helper finds its agreement | its own records | a per-tick index over all bodies |
| strategy workers | only needs the asker's body, as today | the index must also see every asker; a packet may not hold it |
| keeping equal | one writer function; settle from one side | nothing to keep equal |
| goal code in A | the contract scorer changes | none: no reader on the helper sees it |
| who leads | formation must gather from the source only | the asker, as today |

The copy is proposed because every reader reads its own body's records. If the review prefers one record, A loses the scorer change and B gains the index.

## Lifecycle

| event | asker's record | helper's record |
|---|---|---|
| offered | OFFERED | none |
| not accepted in 10 ticks | removed, retry cooldown (today) | none |
| accepted | ACTIVE, expiry +100 | the same |
| expiry | FULFILLED, outcome applied once to both | FULFILLED, no second outcome |
| either dies | FAILED, no social penalty (new) | the same |
| band dissolves | unchanged (today) | unchanged |
| refusal | no refusal path exists; none is added | |

## PR A: the agreement, known to both, no repeat

1. `CooperationPhase`, JOIN_PARTY block: write the accepted record to the helper too.
2. `CooperationIntentBridge.map_decision`: record `need` and `place`; make no offer for a need without a place. Place: guide = `navigation.target`; combat = the objective's place; healer and carry = none.
3. `CooperationDecisionService.select_for_own_needs`: a candidate with a live record with this asker (OFFERED or ACTIVE, either direction) is not asked again.
4. `ContractLifecyclePhase.resolve_expirations`: settle from the source side, write both; end as FAILED when a party is dead.
5. `GroupSystem._formation_partner`: only the source gathers, so the asker leads.
6. `SocialContractGoalScorer`: skips RECRUITMENT, whose target would be the asker's position. LOAN is unchanged.
7. Closes TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.

**Does A touch goal code? Yes**: item 6, and item 1 also wakes `apply_leadership_influence` (the asker's objective becomes a goal of the helper). So A waits for PR 2 with B. Items 2, 3 and 4 alone touch none and could go first if the owner of the order wants a smaller first step.

## PR B: what is still missing, decided on what A shows

Measure first: how often the asker still has an objective at acceptance; which goal the helper adopts; whether it reaches the place; whether the pair comes within 10.

Expected gaps, from reading:

- the copied goal loses `target_position` and `target_entity_id` and becomes REACH_LOCATION: read `place` from the record instead;
- its project does not end with the agreement: give it the contract project id so `contract_objective_outcome` ends it;
- a pressing need or a present danger must outrank it: check the 25 to 40 utility against hunger and threat scores, with the number moved to data;
- a typed-body task (guard or hunt a body) keeps its `target_entity_id`, never when that body is the asker.

Lines leaned on, for the check against PR 2: `social_contract_scorer.py` `score` (not touched by PR 2); `party.py` `apply_leadership_influence`; `intelligence.py` line 56 (the call) and the generic branch of `evaluate_strategic_intent` (about lines 1484 to 1505); `goals/base.py` `GoalScore`.

## Out of scope

Bands for hunting, journeys or guarding; thresholds of the help needs; a refusal path; acceptance by trust or need.

## Bible and ledger

Chapter 07 (contracts) gets a sentence for the second record and the end on death; SOC-05 is unchanged. Ledger and divergences at the milestone.
