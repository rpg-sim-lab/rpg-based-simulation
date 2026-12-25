---
status: active
layer: world
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: open
date: 2026-12-25
tags: []
---

# Investigation: an accepted helper does nothing

Read on main eb8ae68fd. Reading of code only: no run was made. rpg-planner ruled that SOC-05 stands (the helper is never sent to the asker).

## 1. Causes

| claim | where |
|---|---|
| An offer may go to any body within 15 tiles, or to one trusted above 0.7 at any distance | `PartnerCandidateProvider.get_candidates`, `CandidateBudget(spatial_radius=15.0)` in `CooperationPhase` |
| It is accepted at once by a target that has no group | `find_pending_incoming_offer`, `accept_pending_offer` (no other condition) |
| Accepting changes the asker's record only | `CooperationPhase` JOIN_PARTY block: `ContractService.accept_contract(offerer, ...)` |
| A band forms only within 10 tiles | `GroupSystem._formation_partner` |
| The follow code reads the member's own records | `PartyCoordinationSystem.apply_leadership_influence` |
| An accepted offer no longer blocks a new one | `_has_live_recruitment_offer` counts OFFERED only |

The offer is made by `CooperationIntentBridge.map_decision` with `source_id` = the asker. Its terms are `daily_pay`, `duration` (100) and `risk_level`: the need that caused it is not recorded.

## 2. Readers of `strategic.contracts` once the helper holds an ACTIVE agreement

| reader | what it does with the helper's copy | matters for |
|---|---|---|
| `SocialContractGoalScorer` | source is another body, so it scores a goal at the asker's position (LOAN and RECRUITMENT are the only mapped kinds) | breaks SOC-05; A must change it for RECRUITMENT only |
| `apply_leadership_influence` | adds the asker's current objective as a goal (utility 25 to 40) | joins the task, see below |
| `GroupSystem.update_groups`, `_gather_formation` | either body may be scanned first; the lower id becomes holder and leader, so the helper may lead the band | A: decide who leads |
| `GroupSystem._holder_contract`, `dirty` due check | read the holder's copy by id | copies must agree |
| `ContractLifecyclePhase.resolve_expirations` | handles every body's records: two copies would apply the outcome to both parties twice | A: one side must settle it |
| `ContractService.reap_expired_offers` | OFFERED only | none if the copy is written at acceptance |
| `build_pending_offer_index`, `_has_live_recruitment_offer` | OFFERED only | the repeat gate must also count ACTIVE, and the pair |
| `PartnerCandidateProvider` | any record, of any status, lowers availability by 0.3 | the helper becomes a less likely candidate |
| `SocialShaper` milestones | keyed by contract id: not emitted twice | none |
| `contract_objective_outcome` | ends contract projects when the agreement is not ACTIVE; reads only projects with a contract project id | see below |
| `fingerprint`, `canonical_strata` | hashed: state hashes move | expected |
| `_has_contracts_cache`, `work_queue` (ACCEPTED only), movement (POSITION_SWAP only), presenters, live inspector | a flag, nothing, nothing, display | none |

`certification/scenarios.py` writes PROTECTION records directly; `execute_recruit` (nothing issues RECRUIT) already writes both sides and would meet the same double settlement.

### What the joined task would be today (read, not run)

`apply_leadership_influence` builds a goal from the asker's objective with `kind` = the objective kind and `target` = the objective's target string. It copies neither `target_position` nor `target_entity_id`. The winner goes through the generic branch of `evaluate_strategic_intent`, which makes the objective REACH_LOCATION whatever the asker's kind was. So:

- a node id, building id or coordinate string gives the helper the same place;
- a named place (`town_center`, `rest_here`) or a typed body target gives it no place;
- the project id is not a contract project id, so it does not end when the agreement ends or the asker dies.

Also: `GroupSystem.update_groups` already gives band members a `GROUP_OBJECTIVE` directive naming the leader's project kind, after formation and at trust 0.3 or more.

## 3. Does the asker have an active objective when the offer is accepted?

`HelpNeedEvaluator.evaluate` returns nothing without `current_objective_id`, so every offer is made by a body that has one. Acceptance comes at least one tick later. How often it still has one then is **unknown**: no run record available here stores it, and the seed 44 run is on u24. It is counted when A is measured.

## 4. How an agreement ends today

| end | what happens |
|---|---|
| offer not accepted in 10 ticks | the asker's OFFERED record is removed (`reap_expired_offers`), with a retry cooldown |
| 100 ticks after acceptance | FULFILLED, with the good outcome for both (`resolve_expirations`) |
| either party dies | nothing changes the record; a band ends (holder left, leader lost); the record stays ACTIVE and is later settled as a success |
| the band dissolves | the record is not changed |
| refusal, failure, betrayal | no production path for recruitment |

## 5. The needs that make a body ask

| need | when | has a place? |
|---|---|---|
| `combat_support_needed` | high combat risk belief, or a near-death turning point | only if the asker's objective has one; the need itself records none |
| `healer_needed` | HP under 30% | no: the need is the asker's own body |
| `guide_needed` | a navigation target and no region | yes: `navigation.target` |
| `carry_support_needed` | more than 1000 gold | no: it goes where the asker goes |

`HelpNeed` has no place field, and no place or need key reaches the offer. Under the ruling (no place = no offer), `healer_needed` and `carry_support_needed` stop producing offers, and `combat_support_needed` depends on the objective. Recording the place on the agreement is needed for B to read it.

## Open for the plan

- One record with two readers, or a copy on each side. A copy needs one settling side (the source) and a same-tick write of both on every status change.
- Who leads the band when the helper has the lower id.
- Whether the death of a party should end the agreement (it does not today). Criterion 5 needs it.

## 6. Count (one run, `frontier_living_world` seed 42, 1,000 ticks, main eb8ae68fd)

A read-only probe wrapped the need evaluator, the offer and the acceptance; wrapped and unwrapped runs ended with the same state hash. 769 offers, 431 accepted, 147 distinct pairs. An offer with two needs counts under both. One world, one seed.

| need | offers / accepted | objective has a position or body | only the need's place | only a target string |
|---|---|---|---|---|
| combat_support | 645 / 372 | 520 / 283 | 2 / 2 | 123 / 87 |
| guide | 140 / 55 | 135 / 51 | 5 / 4 | 0 |
| healer | 37 / 23 | 37 / 23 | 0 | 0 |
| carry_support | 0 | - | - | - |
| all offers | 769 / 431 | 641 / 340 | 5 / 4 | 123 / 87 |

- The asker still had an objective at acceptance in 429 of 431.
- The objective names an enemy body (`defeat_enemy`) in 104 of the 769 offers.
- Target strings without a position (126, three of them with a need place): `rest_here` 58, `town_center` 28, `blocker_congestion` 24, `20000` 8, `wolf_den` 6, `10006` 2.

## 7. What the tactical resolver gives for a name (read, not run)

`TacticalDecisionSystem._resolve_target_position(state, objective)` gives a position for a resource-node or building id, a coordinate string, a typed body (its live position, alive only), or the objective's own `target_position`. It resolves **no name**: without a `target_position`, `rest_here`, `town_center` and `wolf_den` give nothing. It reads all of `state`, so what the asker knows must be checked by its caller.

## 8. What stops a repeated offer today

One unexpired OFFERED recruitment per asker, whoever the partner (`_has_live_recruitment_offer`); it expires after 10 ticks and then the asker waits 15 (`COOPERATION_OFFER_COOLDOWN_TICKS`). So an offer that is not accepted cannot repeat every tick. An accepted one stops blocking at once.
