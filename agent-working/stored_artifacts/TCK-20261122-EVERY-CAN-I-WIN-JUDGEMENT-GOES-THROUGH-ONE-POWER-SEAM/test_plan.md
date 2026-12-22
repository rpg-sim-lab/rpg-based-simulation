---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM
date: 2026-12-20
tags: [combat, cognition]
---

# Test plan: M1 item 2 PR2

| area | tests |
|---|---|
| D1 | same scene judged before and after the observer picks the target gives the same `company_count`, on a real contextual pair (no monkeypatched `faction_hostile`) |
| D2 | felt-only attacker: KIND_BELIEF, no condition, no company; a felt-only companion is not counted |
| perceived= | a capped list is rejected; None and `uncapped_perceived` give equal results |
| R1 | hungry wolf vs wounded person attacks (xfail removed); tie is no; low wits reads kind belief; merchant (own band small) is wary of a medium body |
| R2 | one hostile a band up outmatches; two equals outmatch; one equal does not; three company hostiles are not double counted |
| R3/R4 | posture table by band difference (equal, +1, +2, -1); goblin_scout vs orc_warchief is risk-rejected at first contact; actor under half hp drops a band |
| R5/R6 | target order prefers the weaker judged band; tie by hp fraction |
| layering | import contracts; the phase takes the judge protocol |
| source | empty allow-list test, with a mutant that reads `apparent_power` in a decision module |
| settings shape | step^1 is not AVOID, step^2 is AVOID; one band-equal hostile is not OUTMATCHED; missing or non-positive ratios are rejected |
| TCK-20260915 | goblin_scout vs orc_warchief is AVOID through `CombatPostureSelector` |
| legality context | PREDATION from a WorkerPacket equals the state's answer; a context without the protocol raises only when PREDATION must be judged |
| consideration | bravery does not change a `judge_power` result (Bible 13.4) |
| no write | judge_power and every changed caller write nothing (existing read-only test extended) |
| determinism | hash run in the kit; company count independent of insertion order (kept from PR1) |

Existing tests expected to change (each listed in the ticket with its reason): test_appraisal, test_safety_retreat_needs_present_threat, test_acting_hostile_is_an_act_not_a_state, test_phase4_* (posture, risk, self estimate, perception), test_capability_driven_targeting, test_phase2_capability_estimate_service (combat cases), test_target_selection_contract (removed with the dead function), test_common_knowledge, test_engagement_candidates, mechanism-registry pins, hash pins.
