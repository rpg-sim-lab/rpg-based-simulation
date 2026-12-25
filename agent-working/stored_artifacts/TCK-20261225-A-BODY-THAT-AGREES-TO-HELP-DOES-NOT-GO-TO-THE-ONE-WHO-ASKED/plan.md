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

Under SOC-05 the helper is never sent to the asker. Facts: investigation.md. No code until scored brain PR 2 is merged.

## Rulings (rpg-planner)

- The task is the asker's active objective if it has a place; else the need's own place; else no offer.
- The asker leads; if it is already in a band, that band's leader stays.
- A party's death ends the agreement: no success, no failure, reputation and trust untouched.
- The helper acts on what it was told. It learns of a change or a death when it perceives the asker, on arrival, or at the agreement's end time.

## The record (for the design-fit review)

| | content |
|---|---|
| agreement | the existing RECRUITMENT `ContractState`, on the asker only; it alone settles |
| helper's knowledge (new) | `StrategicState.agreed_tasks[agreement_id]`: asker id, need, objective kind, place, typed target, until tick |
| written | both in one tick by `CooperationPhase` at acceptance |
| not a second agreement | it has no status and settles nothing; it may be out of date, which is the point |
| several on one body | one per pair; the helper works for the oldest (accept tick, then id) |
| save, load, hash | a new typed field in the serialiser, the canonical strata and the replay fingerprint: hashes move |
| worker packets | the helper reads only its own body (and a perceived asker), so nothing outside its packet |
| later users | escort, guide, hired guard, hunting band, paid work: "who for, what, where, until when" |

Compared with a copy on each side: a copy is a second record with a status, settled twice today and needing every change written to both, which also tells the helper of a death at any distance. Against one record: nothing in hashing or snapshots beyond the one new field; no scan of other bodies.

Compared with installing the helper's project directly at acceptance: that skips goal choice (every action comes from the brain), and losing to hunger would drop the task with the project. So the knowledge is the durable thing and the project comes from the competition.

## Lifecycle

| event | asker's agreement | helper's `agreed_tasks` |
|---|---|---|
| offered | OFFERED | none |
| not accepted in 10 ticks | removed, retry cooldown (today) | none |
| accepted | ACTIVE, expiry +100 | written, until = expiry |
| asker changes its aim | unchanged | updated when the helper perceives the asker |
| expiry | FULFILLED, applied once to both (today) | removed at its own until tick |
| either dies | CANCELLED, no consequences | removed when it perceives the dead asker, arrives, or at until |
| helper reaches the place, asker not perceived | unchanged | removed |
| band dissolves | unchanged | unchanged |

A removed entry ends its project (contract project id, so the existing close path is used, reading `agreed_tasks` instead of the helper's contracts).

## PR A: an agreed helper does the asker's task

One behaviour. Items:

1. `HelpNeed` carries a place (guide: `navigation.target`); `CooperationIntentBridge` records need, objective kind, place and typed target on the offer, and makes no offer without a place.
2. `CooperationDecisionService.select_for_own_needs`: a candidate with a live record with this asker (OFFERED or ACTIVE, either direction) is not asked again.
3. `CooperationPhase` JOIN_PARTY: besides accepting on the asker, write the helper's entry.
4. `ContractLifecyclePhase`: CANCELLED when a party is dead.
5. A scorer over the body's own `agreed_tasks` puts the task into goal choice, with `obj_kind`, `target_pos`, `target_entity_id` (the generic branch reads all three).
6. `SocialContractGoalScorer` skips RECRUITMENT. LOAN is unchanged.
7. `apply_leadership_influence`: it reads the leader's live objective from any distance. Under one record the helper has no contract, so it can only fire on the asker itself, as a bonus on its own objective. Remove it; item 5 replaces it.
8. `_gather_formation`: the asker already holds the record, so it leads; add the case where it is in a band.
9. Closes TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.

A touches goal code (5, 6, 7), so it waits for PR 2. Items 1, 2 and 4 alone touch none.

Is there a PR B? Only if the measurement after A shows one: the utility against hunger and threats (25 to 40 today, moved to data), or a band that never comes within 10.

## Keeping the objective kind

| reader | effect of the asker's kind on the helper | proposed |
|---|---|---|
| `pursue_objective` | `reach_location` walks; other kinds run their action (`_other_objective_step`) | walk kinds stay walks |
| `ObjectiveIntentResolver` | BUY_ITEM, ACCEPT_QUEST, REQUEST_CRAFT, REST would make the helper buy, accept or rest | these become REACH_LOCATION: help is going there |
| harvest at a node | REACH_RESOURCE with a node: the helper harvests too, for itself | keep, the node is shared |
| hostile engagement, danger reports | DEFEAT_ENEMY with a typed body: the helper fights it | keep; never when the body is the asker |
| craft/collect completion, detour | item targets, which have no place | cannot arise |
| typed target not perceived | walks to the told tile, reads no live position (PERC-02) | keep the told tile with the body |

## Count before code (run only on rpg-planner's word)

A scratchpad script, not in the PR: one world, sequential, default flags. It wraps `HelpNeedEvaluator.evaluate` and `accept_contract` to record, changing nothing: per need, whether the objective has a place, only the need has one, or neither; and at acceptance whether the asker still has an objective. The run's hash is compared with an unwrapped run.

## Out of scope and closing notes

Bands for hunting, journeys or guarding; thresholds of help needs; a refusal path; acceptance by trust or need. Follow-up ticket "help that travels to a body" (a hurt or loaded asker with nowhere to go); rpg-planner files it.

## Bible and ledger

Chapter 07 (contracts): the helper's told task and the end on death; SOC-05 unchanged. Ledger and divergences at the milestone.
