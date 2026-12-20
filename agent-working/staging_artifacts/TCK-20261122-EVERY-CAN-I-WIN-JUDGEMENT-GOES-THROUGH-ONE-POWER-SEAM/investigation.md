---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM
date: 2026-12-20
tags: [combat, cognition]
---

# Investigation: M1 item 2 PR2 (every can-I-win read goes through `judge_power`)

Base: origin/main debcc1822. Marks: **[I]** inspected in source, **[F]** inferred, not verified. Nothing was executed.

## Sources
Designer build order, rulings X1 (4938f97b) with amendment e976c259, PR1 rulings, final band cuts; kernel spec item 2; TCK-20261217 stored plan "PR2 open decisions"; rpg-planner dispatch, scope ruling and four designer conditions (2026-12-20).

## Reads that decide "can I win" or compare strength [I]
| # | site | reads today | feeds |
|---|---|---|---|
| R1 | `appraisal.can_overcome` | kind power band vs believed danger | PREDATION / WARY, so hunting, attack permission, feeding-kill, movement engaged tests |
| R2 | `tactical_threat.present_threat_terms` OUTMATCHED | `apparent_power` of hostiles and self | flight, retreat, work wake, rest safety |
| R3 | `perception.OpponentPerceptionService.estimate` | `apparent_power(target)` +15 armed, noise, memory blend | posture |
| R4 | `risk_evaluator` / `selector` | self (level x 20 + atk) / opponent (atk scale) | posture: two scales |
| R5 | `tactical.target_score` via `combat_capability_against` -> `CapabilityEstimateService` combat term | atk, def vs believed danger | focus-fire target choice |
| R6 | `tactical.target_score` tie-break | `h.combat.hp` raw | focus-fire target choice |

Not found by the designer's list: R6, and `select_best_target` (tactical.py:889, lowest hp; no production caller, pinned by test_target_selection_contract.py).

## Read and left (not a power comparison)
Outnumbered panic (head count, `cognition.py:137`); cooperation partner fit (candidate hp fraction under 0.4, visible condition); role-model pick (level, not a fight, flag OFF); `CombatReassessmentService` (no production caller, own hp only); faction `military_strength` (aggregate, not a body); own-hp thresholds; combat resolution, rewards and XP (not judgements).

## Layering [I]
`codebase/structure/importlinter.toml`: `src.domains` / `src.cognition` sit below `src.engine`. `judge_power` is in `src.engine`, so `combat_engagement` and `cognition` cannot call it. The engine already injects a protocol into the engagement phase (`EngagementCandidateSelector`).

## State threading [I]
`relation`, `appraise`, `perceived_hostile`, `attack_allowed` take `(night, tick)`, not state. `perceived_hostile` is called from `candidate_selector` (movement layer and scheduler wake, `when` tuple); `attack_allowed` from `legality.verify_attack_legality(..., state_or_context)`. [F] every caller has the state or a context holding `entities`; to verify first (`domain/combat_actions.py:57` passes `context`).

## Kill reward re-read (designer condition 3) [I]
`progression/combat_xp.py`: kill XP = bonus x level factor x band factor, the band being the KIND's `species.power`, never the individual's cut band. Level is paid once. Gold is `LVL x 5` on AOE kills only. PR2 changes no reward read, so nothing pays for level twice.

## TCK-20260915 (3x mismatch) [F, arithmetic only]
goblin_scout own band small (12.5), orc_warchief 40 = large: two bands, ratio 1.5^-2 = 0.44, death_risk 0.9, safety lock rejects; selector gives AVOID. Also holds on kind belief if the orc's believed danger is high. To confirm by test.
