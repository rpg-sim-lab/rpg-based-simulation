---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM
date: 2026-12-20
tags: [combat, cognition]
---

# Plan v3: M1 item 2 PR2. Every can-I-win read goes through `judge_power`

v1 is commit 9badd9121 (sha256 498f7cba). v2 folds in the designer review (APPROVED_WITH_NOTES, no blocker), its rulings on A-C and rpg-planner's notes; v2 is commit f064626da. v3 folds in the architecture design-fit result (CHANGES on v1): the legality section, the cost counts and its advisories.

Ticket 1122 (ACs fit: empty allow-list source test; measured change ruled by the designer; Bible, parity, divergence). Designer S1 answers its scope 2: "OBSERVED = observer perceives the other NOW and holds an OpponentModel entry for this individual at any tick"; REMEMBERED is C5b's. Facts and site numbers R1-R6: investigation.md.

## Decisions
| id | decision |
|---|---|
| P1 split | PR2 = S2 + S4 for what changes + S5. KindExperience, Bible 13.6's extension and closing TCK-20260913-NO-MECHANISM-... are PR3. PR2's ch.13 says the kind belief is STATIC (the common prior) until PR3. Kernel 5 is counted in PR3. The PR body says hashes move here and will move again in PR3 |
| D1 | company: one context for every body counted, the target included: `combat_engaged=False`, the target's distance from the observer. A `faction_hostile_in(..., distance, engaged)` form in `body_verdicts`; `faction_hostile` calls it |
| D2 | a body is counted only if it passes `perceives` (explicit filter). An unseen felt-hit attacker gets KIND_BELIEF; an "unknown kind" belief is C5b (limit) |
| D3 | FLED alone = FOUGHT, 0.9, current `true_power`; a remembered snapshot is C5b (limit) |
| perceived= | typed: `UncappedPerceived` (frozen tuple built only by `uncapped_perceived(observer, state)` in `perceived_neighbours`); `judge_power` takes that type or None. A capped list cannot be passed by mistake (mypy + one runtime check). A wrapper class, not a `NewType` over `list`: a NewType is erased at run time, so a capped list would pass the seam unnoticed |
| roles | band-cut consequences: predation pairs and avoid reasons split by human role (merchant, blacksmith, others); goblin warlord fights started against it and lost, reported |
| rewards | no change (investigation: level is paid once). If a change turns out to be needed, it goes to the designer before any run. Limit, stated beside the band mismatches: kill XP uses the KIND band, so a goblin warlord kill pays as small |
| R3/R4 shape | as designed: one band stronger falls to risk, two bands is AVOID |
| settings (#715 6997644382) | the selector's AVOID multiplier (`selector.py`, 1.5) and `OUTMATCH_RATIO` (`tactical_threat.py`, 1.5) move into `power_settings.yaml` at their current values, validated, no code default. No data value changes. One band sits exactly on the AVOID boundary (opponent = self x 1.5, the test is strict >), so both sides are computed the same way |

## Design: how each read changes
- **Layering.** `PowerJudgement` and `PowerBasis` move to `domains/combat_engagement/schema.py` (re-exported by `power_judgement`). The engine passes a `judge(observer, other, state)` protocol into the engagement phase, beside the candidate selector. This adds no new domain -> engine edge (`combat_engagement` already has `learning -> engine.apply` and `phase -> engine.spatial_query`, `importlinter.toml:95-96`); the protocol follows `EngagementCandidateSelector`.
- **R1** `can_overcome(entity, other, state)` returns `judge_power(...).can_overcome`. No new veto in `appraise` (N6). `appraise`, `relation`, `perceived_hostile`, `attack_allowed` take `state` in place of `(night, tick)`; callers updated (tactical, opening_steps, engagement_candidates, tactical_avoid, candidate_selector + scheduler, legality, hostility).
- **R2** `present_threat_terms(entity, hostiles, state)`: each near hostile weighs `step ^ (base_band + condition_delta - own_band)`; OUTMATCHED when the sum >= the data ratio (1.5). The company term is left out: the sum already counts the group (ruling A). At step 1.5: one equal hostile = 1.0 (not), two equal = 2.0, one a band stronger = 1.5, three a band weaker = 2.0 (all outmatched). Callers: present_threats, safety_retreat_warranted, need_yields/in_danger, work_wake, present_threat goals.
- **R3, R4** one scale: self = `true_power(actor)`, opponent = self x `step ^ (perceived_band - own_band)`. `SelfCombatEstimate.estimated_power`, apparent_power's 0.7/0.3, the +15 for a weapon, the magnitude noise and the 0.4/0.6 memory blend leave the decision. Kept: self constraints (near death, no stamina), memory's confidence/uncertainty step, gap uncertainty read on the scaled gap. `OpponentModel.estimated_power` is still written and feeds salience only.
  - With step 1.5: equal bands = ratio 1; one band stronger = 0.67 (not AVOID, the selector's test is strict >); two = 0.44 (AVOID, safety lock).
- **R5** `target_score` orders by `own_band - perceived_band` (judged once per hostile). `combat_capability_against` and the combat term of `CapabilityEstimateService` have no other caller: deleted with their tests (ruling B; the architecture review confirmed no flag-OFF consumer: the only producer is `CapabilityContext.for_combat` at `common_knowledge.py:68`). Also removed: `combat_capability_against` from `common_knowledge.py` `__all__` and docstring; the `combat_enemies` field and `for_combat` go from `CapabilityContext` entirely. Ledger: `combat_movement.yaml` COMB-316 and the matching `strategic_cognition.yaml` rows. Tests: test_target_selection_contract, test_capability_driven_targeting, test_common_knowledge, test_phase2_capability_estimate_service. COMB-316 is rewritten to say the seam is the only combat-capability read; the row is not dropped.
- **R6** raw `h.combat.hp` becomes the visible fraction `hp / max_hp` (ruling C). `select_best_target` (dead, reads hp) is deleted with its test.
- **Source test**, empty allow-list: outside `power.py` and `power_judgement.py`, no module in the decision dirs imports or calls `true_power`, `apparent_power`, `believed_danger_rank`, `combat_capability_against`, reads `SelfCombatEstimate.estimated_power`, or compares `.combat.atk` / `.def_stat`. `true_power(actor)` for the posture number (R3) moves into the seam's result (`own_power`), so no exception is needed.
- **Registry.** Bind `power_judgement.py::judge_power` under `combat_engagement` (rpg-planner owns the content); update the completeness pins with dated comments.

## What the judge reads, and legality (blocking edit 2) [I]
- The context on the attack path is NOT always `AuthoritativeState`. `executor.py:156` and `pipeline_phases/actions.py:308` pass the state; the parallel worker passes its `WorkerPacket` (`worker_logic.py:40`, and `execute_brain(packet, ...)` for the whole tactical pass). So narrowing to `AuthoritativeState` would break the parallel path.
- A `JudgementContext` protocol (in `src/engine`): `tick`, `world_time`, `entities`, `spatial_grid` or what `get_neighbor_view` needs. `AuthoritativeState` and `WorkerPacket` both satisfy it; the packet carries `all_entities=state.entities` (`executor.py:328`), so company counts are the same under both executors. `judge_power`, `uncapped_perceived`, `relation`, `appraise`, `perceived_hostile`, `attack_allowed` take it.
- `verify_attack_legality` passes its `state_or_context` on. `attack_allowed` decides by faction verdict and recent hit first, which need only the tick; only the PREDATION branch needs the whole protocol. A context that lacks it raises `TypeError` there: a defect is loud, never a silent refusal or permission. `combat_actions.py:57` keeps its `if context:` guard (no context, no legality check, as today).
- One clock: `night` and `tick` come from the context. The `night=` keyword of `verify_attack_legality` has no `src` caller; it is removed and the tests that pass it set `world_time`.
- `candidate_selector.py:121 _adjacent_hostile` and the two methods that call it take the context in place of the `when` tuple (`clock_of` goes).
- Tests: PREDATION legality from a `WorkerPacket` equals the answer from the state; a context without the protocol raises only when PREDATION must be judged; faction and recent-hit permission are unchanged without it.

## Cost (no optimisation; report)
Each `judge_power` call that sees the other scans the observer's uncapped neighbourhood. R1 now sits on the movement and scheduler path. Named risk: `perceives` runs over an uncapped radius-10 neighbourhood for each `relation()` call that reaches the seam, recomputed for every other body in the same tick. The kit reports judge_power calls per tick and tick wall time, base vs head, per world. Over the 3% bar is flagged before readiness (rpg-planner, then the owner through the lead).

## Docs (same PR)
Bible 13.2, 13.3, 13.9 (its "Where the noise applies" paragraph is rewritten: the noise and the 0.4/0.6 blend leave the decision), header and limits (D2 unknown kind, D3 snapshot, static belief until PR3); 13.6's "has fought it" sentence only; tactical_contract AGENCY-07 line; conflict-combat "Engineering" line; parity rows in strategic_cognition and combat_movement; divergence (Intentional Gameplay Change); register.

## Steps (commits)
1. State threading only, no behaviour change (hash check in the kit's step-1 arm).
2. Typed perceived set, D1, D2.
3. R1, R2. 4. R3, R4 with the injected protocol. 5. R5, R6, dead code. 6. Source test, registry, docs, parity.

## Kit asked (no host run without your approval)
`tools.test_architecture.behaviour_kit` base debcc1822-or-newer vs head: state/canonical hashes (expected to MOVE after step 1; equal at step 1), 7200-tick finals, hunger rows, predation pairs (split by human role), SimQ anchor sample with moved cells, @slow in tests/mechanic_scenarios and every touched test domain, mypy, ruff, health, import contracts.
Full test dirs for S10: tests/unit, tests/integration, tests/mechanic_scenarios, tests/tools, tests/architecture.
Own counts, pre-registered (spy on an evidence branch): B1 appraisals reading another's true stats without wits/exposure: 0. B2 verdicts differing from a recompute of the logged inputs: 0. B4 the wolf xfail passes and is removed. B5 band recomputed from true_power differs: 0 (t0 and after level-ups). B6 decision reads of SelfCombatEstimate power or apparent_power: 0. B7 judgements comparing two scales: 0. Reported: B8 verdict flips vs base by posture, split by kind pair AND human role; hunts, flights, wary avoidance, engagements by kind pair and human role; deaths by cause.
S5 re-reads: TCK-20260915 (close if first contact refuses; its test confirms AVOID through the selector, not only the 0.44 ratio), kill reward (above).

## Scope guards
No KindExperience, no new durable field, no band or data value change, no name/faction/species branch in the seam, no reward change, no optimisation.

## Cost bar and STOP rule (rpg-planner, 2026-12-20)
- **Cost bar, pre-registered.** R1 puts `judge_power` (an uncapped neighbourhood scan) inside `appraise` / `relation` on the movement and scheduler path, where relation calls run into the hundreds of thousands per run (q112, rpg-planner). Report tick wall time, base vs head, per world, against a 3% bar. Over the bar is an owner ask through the lead, not a silent fix; optimisation stays out of scope. Step 1 (state threading) has its own hash-equal arm in the kit.
- **STOP rule (#1093 7859255892).** The kit reports extinctions per world, base vs head. Any NEW extinction is a STOP to rpg-planner before anything else.
- The kit ask waits until the plan is final.

Amendment (step 1, rpg-planner 2026-12-20): `spatial_grid` not a protocol member; DomainView getattr fallback, reason: AuthoritativeState has no field.
