---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN
phase: inprogress
date: 2026-12-14
tags: [combat, cognition]
---

# TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN

## Title
A held ENTITY_MOVE pursuit runs ~190 ticks with no brain re-decision, and the adjacency wake does not use the attack reach rule, so mutual pursuers lock diagonally with 0 hits

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
Planned: files 6; src 20-80; layers 2. Actual: 29 files outside agent-working (18 in src and data); exceeding it was ruled fine (rpg-planner 2026-12-15).

## Request Summary
Owner decision #1093 7705100833 (2026-12-14, "Merge #1133, then P1"): after #1133 merges, a separate P1 ticket and PR. "A held pursuit is re-decided by the brain on a bounded cadence, and the wake rule uses the same reach rule as attacks. General rules, no diagonal case (7651419538, 7506452892). The ONE SimQ re-anchor waits for that P1."

Evidence (lane B, PR #1133 investigation; pre-existing code on main):
- q24 (urban_political s42 200t): pairs 16/18, 16/20, 14/18 stand diagonal to their target from about t10 to t199 with 0 hits.
- q27 (2 bodies, main = head): with a held mutual pursuit, an even Manhattan distance locks (0 hits in 20 ticks) and an odd one closes. With real goals the 2-body pursuit is dropped (WAYROUND_GIVE_UP ~t18).
- q28 (spy trace t10-60, controls passed): ONE held ENTITY_MOVE pursuit is carried ~190 ticks with no brain, tactical or reflex re-decision. The decision-32 wake fires only for an orthogonal hostile. The give-up counters reset in a 4-body cycle (14/16/18/20) and never trip (causation inferred).
- This also conflicts with owner 7548260204 ("every action comes from the brain").

## Scope
1. Bounded re-decision: a held ENTITY_MOVE pursuit (entity-tracking move) is released to the brain on a bounded cadence, so the brain re-decides with current perception. One general rule for every held entity-tracking move, with no geometry case. The cadence value lives in data/config (sim settings belong in data files), not as a hard-coded constant. Reuse the existing held-task wake path in `src/engine/scheduler.py` (`_held_needs_wake` family, `should_run`, `NEED_WAKE_CADENCE` pattern) rather than a new mechanism.
2. Wake reach: decision-32's `unengaged_adjacent_hostile` (`src/engine/candidate_selector.py` `_adjacent_hostile`, orthogonal tiles) uses the same reach rule as attack legality (`_target_in_attack_reach`: Manhattan distance <= `combat.range`, melee needs dist <= 1). One shared predicate, so wake, pursuit completion and attack legality cannot disagree. Note: for melee this is still the 4 orthogonal tiles, so item 2 alone does not break the diagonal lock. Item 1 is the fix for the lock; item 2 makes ranged bodies wake at their own reach.
3. Give-up counter reset in the 4-body cycle: investigate why the counters reset (q28) and say whether items 1-2 make it moot. Fix it here only if it is a general defect with the same root, otherwise file a follow-up.
4. Tests: the mutual-pursuit repro from lane B (parked as a patch file in its #1133 out dir; 2 bodies at even distance, held pursuit) must show hits within a bounded number of ticks. Add a 4-body cycle test from the q28 shape (built from a real dump, not hand-made). Add a mutant that removes the cadence release and shows the lock returns.
5. Docs and parity: ch04 (held tasks and wake), ch02 if reach wording changes, `intentional_divergences.md` (relation to 2.89 "a blocked held move is released to the brain" and 2.74), and the parity ledger rows in `combat_movement.yaml` / `strategic_cognition.yaml`.

## Out of Scope
- Changing movement step rules (the even/odd parity of swapping diagonals). Re-deciding is the fix, not a new step rule. Lane B's same-tick-position movement design is rejected here: it depends on id order, leaves cycles stale, and is a new read against `docs/engine/authoritative_pipeline.md`.
- Any diagonal-specific condition (owner 7651419538).
- The cognition milestone rework of reflex lists. This ticket only makes held pursuits go back through the brain.
- Re-anchoring. The ONE re-anchor (TCK-20261214-ONE-RE-ANCHOR-...) follows this ticket.

## Acceptance Criteria
- In the q24 setup (urban_political s42 200t), each of the three pairs lands hits (> 0) and its longest no-hit diagonal stretch falls from ~190 ticks to within a few cadences. Measured on the final head and shown per pair. (Amended 2026-12-15 by rpg-planner: the original wording was "no more than the cadence plus one brain turn", written before the press/hold choice became a seeded weighted draw, which gives a geometric tail. q40 on 08e37394c measured 11/13/20 ticks with 4/3/5 hits, against q34's 188/190/189 with 0. The PR body states both.)
- The 2-body even-distance repro lands a hit within a bounded number of ticks. Its mutant (release removed) locks again.
- Wake, pursuit completion and attack legality use one reach predicate (unit test over melee and ranged).
- A new SimQ sample vs main, with grade moves listed per key and pillar, sent to rpg-planner before readiness. Balance moves do not block (owner 7506452892). Unexplained drops are traced before readiness.
- Docs, divergence entry and parity rows updated in the same PR.
- Slow tests (owner #1093 7709730784): the test kit runs the @slow tests in every test domain the PR touches, at least tests/mechanic_scenarios, and the PR body lists them before readiness. Include test_defeat_deaths_are_recorded_in_unscripted_corpus_play, which is red on main since #1123 (TCK-20261214-THE-SLOW-DEFEAT-...). Report its result on the P1 head; it stays red unless the P1 fixes it.
- Contract counts: #1133's SimQ sample (q31, head ec0e9bdd3 vs main 8701f6b36, output /mnt/data2/rpg-measure/engage-rejected/simq_sample_v1/ec0e9bdd3-1215-001705) shows untraced contract drops. urban s42 200t: contract_completed 64->19, milestone_completed 258->82, expired_offer 25->54. urban s42 1000t: completed 406->210. crowded s123 200t: milestone 186->98. Hypothesis, not verified: contract parties held in locked pursuits let offers expire. This ticket's sample reports the same counts per key against main 8701f6b36 and against ec0e9bdd3. If they do not recover, file a trace ticket before the ONE re-anchor.

## Related Tickets
- TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED (PR #1133, where it was found; merges first)
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (waits for this one)
- TCK-20261008-A-SUBJECT-NOTICES-AN-UNENGAGED-HOSTILE-COMING-ADJACENT-AND-DECIDES-DECISION-32
- TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-TARGET-IS-NEVER-RE-DECIDED
- TCK-20261005-ENTITIES-ARRIVE-ADJACENT-TO-A-LIVE-TARGET-AND-STILL-NEVER-ATTACK
- TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON (2.220 give-up memory)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (scheduling, held tasks, decision 32)
- docs/mechanics/02_combat_laws.md (attack legality / reach)
- docs/engine/contracts/tactical_contract.md section 3 (pursuit)
- docs/guidelines/intentional_divergences.md 2.74, 2.89, 2.213, 2.220
- docs/parity_ledger/combat_movement.yaml, strategic_cognition.yaml

## Related Stored Artifacts
- Lane B's #1133 trace outputs under /mnt/data2/rpg-measure/engage-rejected/ (q24 jitter, q27 mutual_pursuit_repro, q28 pursuit_hold_kit_v1 b7d3965e, spy 3c1d5d4f). These are lane B's own archive copies (S13 deletes after #1133 closes), so copy any summary this ticket needs into its investigation.md first.

## Related Code Areas
- src/engine/scheduler.py (held-task wake, `_is_woken`, decision 32)
- src/engine/candidate_selector.py (`_adjacent_hostile`, `unengaged_adjacent_hostile`, `_target_in_attack_reach`)
- src/engine/movement.py (way-round give-up, WAYROUND_GIVE_UP)
- src/engine/cadence.py
- tests/unit/engine/test_pressing_need_wakes_a_held_move.py, test_pursuit_completion.py, tests/mechanic_scenarios/test_conflict04_movement_layer.py

## Assumptions / Open Questions
- Cadence value: start from an existing brain cadence (strategic_intelligence) unless the investigation shows a reason not to. The value is a tuning setting, so balance does not block it.
- Whether a cadence release of a held pursuit counts as a "background" brain run (LOD/throttle apply) or an event like decision 32 (never throttled). The investigator proposes one, and rpg-planner rules on it before Implement.
- Dispatch after #1133 merges (one-item branches, owner 7187036170). It touches different files from #1133 (candidate_selector/scheduler vs combat_engagement/phase.py), so the investigation may start earlier on a main-based branch.

## Durable state, lifecycle and clocks
No new durable state expected. The release is computed from tick + id on a cadence (like `NEED_WAKE_CADENCE`). If the investigation needs a stored "held since" tick, it gets a typed field on the task with a lifecycle and tests.

## Problem
A pursuit the entity holds is never re-decided, and the wake only fires for orthogonal hostiles. So mutual pursuers at an even distance swap diagonals for the whole run with no hit and no new decision.

## Approach
Release held entity-tracking moves to the brain on a bounded, data-configured cadence, and make the wake use the attack reach predicate.

## Revert Path
One commit on scheduler/candidate_selector plus tests and the config value. Reverting restores the current held behaviour. Anchors are untouched until the ONE re-anchor.

## Implementation Notes
- A release alone does not break the lock: the woken brain re-issues the same step (probe q34/q35, investigation.md). Added the rule rpg-planner ruled: `TaskComponent.approach` plus a bravery-weighted, seeded press-on-or-wait choice.
- "Quarry is moving" is a recent step (perceived) or a changed position, judged from where the subject stood at its last decision: under an even cadence a swapping quarry is on the same tile at every wake.
- Inherited latent defect, not fixed here: TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER.
- Give-up counters (scope 3): no change to `wayround_after_event`; to be measured on the final head.

## Test Summary
- Two identical bodies, 20 seeds (engagement off; with it on they judge each other "avoid" and never strike): waking on different ticks 20/20 hit within 60 ticks, worst 30, 11/20 within 15; on the same tick 19/20, worst 44, one seed beyond 60. Floors sit just below these counts. About 1 in 64 is expected beyond six wakes.
- urban_political s42 200t as built (head 08e37394c vs main b18564299), longest no-hit diagonal stretch: 14<->18 188 -> 11 ticks, 16<->18 190 -> 13, 16<->20 189 -> 20; hits 0 -> 4 / 3 / 5. Against the original AC "cadence plus one brain turn" (~11): met by one pair; the AC was amended by rpg-planner to "within a few cadences, hits > 0".
- SimQ sample (head b63b86b11 vs main b18564299): 34 cells PASS, 21 OUT, 5 newly not PASS against base (urban_political s123 500t COMBAT; s42 1000t ECONOMY and SURVIVAL; s42 200t SOCIAL; crowded_frontier s123 200t COMBAT, upward).
- Contract counts, completed / milestone / expired (head | main b18564299 | main 8701f6b36, before #1133): urban s123 500t 120/366/96 | 89/262/116 | 87/247/148; urban s42 1000t 319/945/145 | 210/632/304 | 406/1214/147; urban s42 200t 27/101/29 | 19/82/54 | 64/258/25; frontier s42 200t 68/293/56 | 63/252/68 | 77/322/60; crowded s123 200t 41/146/94 | 29/98/105 | 36/186/80. Above current main on every key, only partly back to the pre-#1133 counts.
- Extractor kernel pins re-recorded (lifecycle scenario, 26 rows); identical under two hash seeds.
- Not ours: the restore per-tick digest and `bravery_quartile` tests fail on main too under one test order.

## Files Changed

## Completion Summary
Observation, untraced and pre-existing: pairs 15<->30 (50 ticks, 126-175) and 17<->21 (34 ticks, 126-159) stand still diagonal with 0-2 hits, identical on main and head. Not this lock; no ticket yet (rpg-planner).
