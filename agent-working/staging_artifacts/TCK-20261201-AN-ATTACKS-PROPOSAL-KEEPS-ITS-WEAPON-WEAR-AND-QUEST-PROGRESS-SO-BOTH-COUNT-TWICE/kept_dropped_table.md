---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
phase: open
date: 2026-12-01
tags: [combat]
---

# Kept / dropped table, one row per EntityUpdate field (written before any src; INSPECTED, nothing run)

Source: the class `EntityUpdate` (src/core/updates.py:257-299 on main 8e7dee82a), 31 fields, in declaration order. The rule is an ALLOWLIST computed from `dataclasses.fields(EntityUpdate)`: the function
builds the result from the kept fields only, so a field added to EntityUpdate later comes back as its default unless it is listed (the unit file `tests/unit/pipeline/test_trust_boundary_act_allowlist.py` sets every
non-kept field to a sentinel and requires the default back). Applied to an ENTITY_ACT proposal only: the result whose `work_id == packet_work_id(tick, entity_id, "ENTITY_ACT")`, through `trust.authoritative_result_update(result, tick)`, the kernel's one line in `Kernel._phase_resolution`.
The FINAL ALLOWLIST (plan.md CURRENT RULE): `entity_id`, `task`, `navigation` (with `lodged_in_set`), `interaction` with `progress_delta=0.0`, `resource_transfers=[]`, nothing else.

| # | field | after the strip | why (what an act puts there, and who reads it) |
|---|---|---|---|
| 1 | entity_id | KEPT | the key of the update |
| 2 | kind_set | DROPPED | no act produces it |
| 3 | new_position | DROPPED | direct movement is already rejected by the trust boundary; an inn's bed claim (`lodge_claim`, lodging.py:150) carries it: see note N1 |
| 4 | moved_this_tick | DROPPED | same as new_position (note N1) |
| 5 | readiness_delta | DROPPED | the boundary already zeroes it; the routing charges readiness once |
| 6 | active | DROPPED | no act produces it |
| 7 | interaction | KEPT with `progress_delta=0.0` | actor_validity reads its PRESENCE (actor_validity.py:88) and turns a blocked actor's into `reset=True`; the compactor prunes an EMPTY one, so target, kind and reset stay and only the summed progress goes; INTERACT and WORK reset survive |
| 8 | resource_transfers | DROPPED, `[]` | the routing makes the real transfer; the proposal's copy doubled EAT, REST and REPAIR and was the ONLY SELL copy (S1: the routing makes it once). The routing consumes the proposal's transfers through its working body (actions.py:231, patches.py:492): intended removal, owner 7297622212 |
| 9 | identity | DROPPED | skill cooldowns (SKILL's proposal made the routing refuse it), unspent AP, craft target: the routing sets them once |
| 10 | attributes | DROPPED | ALLOCATE_AP: the routing applies it once |
| 11 | inventory | DROPPED | already dropped by the boundary |
| 12 | strategic | DROPPED | RECRUIT, TEAM_UP, TRADE, PROPOSE_MARRIAGE: the routing applies them once; no reader of the proposal's copy found |
| 13 | biological | DROPPED | EAT/SLEEP/REST effects: the routing applies them once; the boundary already drops the field |
| 14 | social | DROPPED | no own-id act effect |
| 15 | quest | DROPPED | the HUNT step (+1 on a kill) and the AOE step: doubled on main; the routing credits once |
| 16 | reward | DROPPED | already dropped by the boundary |
| 17 | lifecycle | DROPPED | not an act output |
| 18 | combat | DROPPED | already dropped by the boundary |
| 19 | equipment | DROPPED | weapon wear -1.0 was doubled on main; the routing wears once (ch02 section 3) |
| 20 | navigation | KEPT (with `lodged_in_set`) | a swing waiting for readiness shows its `failure_reason` through it; `service_refusal_*` stay as on main; `lodged_in_set` stays because the designer does not widen the branch (bed-claim finding, own ticket TCK-20261201-A-BED-CLAIM-SHIELDS-AND-LODGES-A-BODY-BEFORE-THE-BED-IS-GRANTED, P3) |
| 21 | task | KEPT | `TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=...)` is attached to every act result (executor.py:162-169, worker_logic.py:42-45) and is never a no-op: it keeps a blocked actor cleaned and rejected (row E) |
| 22 | stamina_update | DROPPED | SKILL and ATTACK drain: doubled on main; the routing drains once |
| 23 | wound_update | DROPPED | not an own-id act output |
| 24 | status_effect_update | DROPPED | no producer in src (text search) |
| 25 | group_id_set | DROPPED | not an act output |
| 26 | self_model_bundle_set | DROPPED | not an act output |
| 27 | cognition_bundle_set | DROPPED | ATTACK's combat learning (flag ON): learned twice on main (C1), and a refused swing taught a win that did not happen (C3) |
| 28 | intent_results | DROPPED | produced by the resolver, not by an act |
| 29 | property_updates | DROPPED | no own-id act output |
| 30 | pending_action_intent | DROPPED | belongs to the information phases |
| 31 | navigation_experience | DROPPED | produced by the movement/navigation systems, not by an act |

## Notes
- **N1 (disclosed behaviour change; owner fyi #715 7300011852; designer 9a993893):** the REST bed claim (`lodge_claim`, lodging.py:143-151) carries `new_position` and `moved_this_tick=True`. A real lodger stands BESIDE the inn, so the claim's own move is not pruned: the compactor (compactor.py:92-98) drops `new_position` only when it equals the body's current position (the bed rows that stand ON the inn's tile are pruned there, which is why the first rows hid this). On main the trust boundary (trust.py:129-148) then writes one GLOBAL_PROPOSAL rejection (UNTRUSTED_DIRECT_MOVEMENT) and `navigation.failure_reason`, which lands in the KEPT navigation's `last_failure_reason`. That value is read by information/phase.py:130, which can turn it into a `claim_failed_search` observation (a belief path: with ENABLE_BELIEF_ASSIMILATION on it can contradict a lead whose subject is the body's objective target); strategic intelligence.py:354 passes it on as `navigation_failure`; presenter and inspector only display it. The strip drops `new_position` and `moved_this_tick` (rows 3-4) before the boundary, so the false rejection and code are gone and the body still lodges. No frequency claim (not measured). Row N1 (`test_N1_a_healthy_rest_from_beside_the_inn_...`) tests it; the own job REPORTS failed-search observations from lodging and lead contradictions, BASE vs FIX. Anything beyond the missing rejection and code = STOP.
- **ALLOCATE_AP:** no decision emits it today (text search), so the row `test_AP_allocate_ap_...` is a unit-level reachability row: main spends 2 AP and adds 2 strength for a 1-point allocation (the proposal's `identity.unspent_ap_delta` and `attributes` deltas are summed), branch 1 and 1, atk +2 once.
- **Readers:** the reader table (plan.md, CURRENT RULE) covers `resource_transfers` and `interaction` from the strip to the routing (dirty marking, compactor, trust boundary, actor_validity, blacksmith, routing); no reader of any other dropped field was found by text search between the strip and the routing: memory_update, habit, role_model, self_model, cooperation and contracts show no read of the proposal's copy. Not a proof. Any reader of a dropped field found later = STOP to the designer (owner 7286920627).
- **Brain decisions are not touched:** the allowlist applies only to a result whose work id is the ENTITY_ACT packet id of its own entity; an ENTITY_BRAIN or ENTITY_MOVE result keeps every field it keeps today (S-1 ruling 8adecba1).
