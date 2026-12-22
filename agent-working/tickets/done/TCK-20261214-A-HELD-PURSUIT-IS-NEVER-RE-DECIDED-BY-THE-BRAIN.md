---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN
phase: done
date: 2026-12-14
tags: [combat, cognition]
---

# TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN

## Title
A held ENTITY_MOVE pursuit runs ~190 ticks with no brain re-decision, and the adjacency wake does not use the attack reach rule, so mutual pursuers lock diagonally with 0 hits

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
Planned: files 6; src 20-80; layers 2. Actual: 29 files outside agent-working (18 in src and data); the plan grew with the shared reach predicate, the code-health extractions (CatalogRepository._registries_by_kind, MoveMoment, canonical_task) and the registry pins. Route R3 is the computed route (declared R2 was lighter).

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
New durable state: `TaskComponent.approach` (`src/core/state.py`, the last field), a typed frozen model `ApproachMemory` (`src/core/approach_memory.py`: quarry_id, distance, quarry_position, own_position), the quarry as seen at the subject's last closing move. It survives across ticks; the release itself is still computed from tick + id on a data cadence (like `NEED_WAKE_CADENCE`), no stored clock.
- Writer and lifecycle: the tactical pass stages it as `TaskPatch.approach_set` with every move that closes on a quarry (pursuit, intercept, bracketing; `remember_approach`, `tactical_approach.py`). `TaskPatch.apply` (`src/engine/patches.py`) keeps it only while the task is still an `ENTITY_MOVE` naming that quarry (`approach_after`); any other task, a wait and an attack drop it. Nothing else writes it.
- Checkpoint and hash: it is a checkpoint field (`FIELD_RULES` row `approach`, fill None, so a checkpoint that predates it restores with None). It is in the canonical hash through `approach_memory.canonical_task` (omitted when None, so a task with none hashes as before; this replaced `TaskComponent.to_canonical_dict`, a real move). No fixture or checkpoint file in the repo carries `approach` (searched tests/fixtures and data).
- Inspection: it is part of the entity's task in the state dump and in the checkpoint; no API presenter exposes it (not a read model).
- Tests: tests/unit/engine/test_held_pursuit_redecided.py (`test_the_memory_lives_only_while_the_move_names_that_quarry`, `test_a_checkpoint_that_predates_the_memory_restores_with_none`, `test_remembering_the_approach_keeps_everything_the_move_already_staged`, `test_otherwise_the_approach_goes_on`); tests/unit/engine/test_checkpoint_group_fields.py (the FIELD_RULES set) and canonical_reference.py (the hash reference); the cadence setting: tests/unit/content/test_pursuit_settings.py.

## Problem
A pursuit the entity holds is never re-decided, and the wake only fires for orthogonal hostiles. So mutual pursuers at an even distance swap diagonals for the whole run with no hit and no new decision. Where it was: the wake test `_is_woken` at src/engine/scheduler.py:103 (on b18564299) and the decision-32 bound at src/engine/scheduler.py:19; the held move is carried by `MovementSystem` (src/engine/movement.py:290 counts only way-round events).

## Approach
Release held entity-tracking moves to the brain on a bounded, data-configured cadence, and make the wake use the attack reach predicate.

## Revert Path
Revert the squash commit. It removes: `ApproachMemory` and `TaskComponent.approach` (and the move of the task's hashed form to `approach_memory.canonical_task`, which restores `TaskComponent.to_canonical_dict`); data/content/movement/pursuit_settings.yaml and its loader; the shared reach predicate (`effective_attack_range` / `in_attack_reach` in legality.py, used by the wake and pursuit completion) and divergences 2.270 and 2.271; the two `tactical_decision` registry entries, with the pins `scope_files` 423 -> 420 and `unbound_files` 280 -> 278; the 26 re-recorded kernel_runs.jsonl rows; the `CatalogRepository._registries_by_kind` and `MoveMoment` extractions. No saved checkpoint or fixture carries `approach` (the field restores as None), so nothing else needs rewriting. Anchors are untouched until the ONE re-anchor.

## Implementation Notes
- Post-close note (rpg-planner 2026-12-21): run trees deleted 2026-12-19 11:26Z, owner-approved via the lead (#1139 accepted q54): held-pursuit final_v2, final_v4, final_v5 and tests_v2 (superseded or uncited); final_v6 and tests_v3 kept as the cited evidence. Log: /mnt/data2/rpg-measure/held-pursuit/delete_log_rpg_planner.txt.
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
- Final kit q54 (head e4566e7c4, final_v6): tests/unit 4938+3271+4808 = 13017 and the 15 other test dirs 12722, every step accounted for (selected = accounted, no INTERNALERROR); heavy 8/8; slow (`-m slow --resource-budget large` over tests/mechanic_scenarios, tests/unit/engine, content, observability, tools, tests/integration) 65 ran, 1 red; mypy 0 new; code health OK (2 new, 2 worse, 143 improved; 4 report-only jscpd rows in untouched src/observability files); import contracts 17 kept, 0 broken; the completeness pin: scope_files 420 -> 423 and unbound_files 278 -> 280 (`test_wider_scope_numbers_pinned`).
- 28 red ids, each rerun alone on head and main: fail on both: test_defeat_deaths_are_recorded_in_unscripted_corpus_play (red on main since #1123) and tests/tools/test_generate_registry.py no-drift; pass alone on both: test_kernel_run_output_stays_out_of_data_runs, test_phase9_mining x2, perf memory x2 (test_bench_harness_memory, test_memory_pass), and 21 tests/visual_assets/test_closed_draft_fixtures.py cases (resource time limit exceeded at the module fixture `fresh_exports`, tests/conftest.py:90). No head-only red.
- Give-up counters (q56, urban s42 200t, main vs head; q55 stopped at rc 13 on a defect in my probe, which read --out after pair_spy.main() had rewritten sys.argv, and answers nothing): calls 174 -> 135, "target moved" resets 51 -> 10; 31 calls passed the step limit, on the same 10 bodies with the same maxima (3) on both arms; body 18: 48 calls -> 4. No change to wayround_after_event. Under F1, a way-round count against a target that moves more than one tile always restarts at 1. That is by design, so the way-round give-up cannot bound a pursuit of a moving quarry. This PR bounds that pursuit by the brain re-decision instead. The 10 bodies whose count passed the step limit predate this change. Actual give-up outcomes were not measured (the probe records counts only).
- Host runs: q34/q35 probes, q39 tests, q40 acceptance pairs, q41 reds, q42 order, q43/q45 pins and event moves, q44 SimQ, q48 trace, q47/q51/q53/q54 final kits (q54 = final_v6, the accepted one), q55 give-up v1 (stopped, probe defect), q56 give-up v2 (accepted).
- Known gap: five SimQ cells are not explained by a trace: urban s123 500t COMBAT and PROGRESSION (UNTRACED, the draw diverges after about t116), urban s42 1000t ECONOMY and crowded s123 200t COMBAT (OBSERVED only), and urban s42 1000t SURVIVAL only partly traced. Killers are not in the scored events.
- Known gap: contract completions stay below pre-#1133 on urban s42 200t, urban s42 1000t and frontier s42 200t (TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX).
- Known gap: give-up outcomes (WAYROUND_GIVE_UP and the other give-ups) were not measured; the probe records counts only.
- Known gap: two reds fail on main as well (test_defeat_deaths_are_recorded_in_unscripted_corpus_play, tests/tools test_generate_registry no-drift).
- Known gap: the corpus_diversity slow guards were not run; 5 are UNOWNED red on main and go to the ONE re-anchor (scope 4). The SimQ sample (q44) is not those guards, so grade stability is not covered here.
- SimQ provenance: measured at b63b86b11; the 6 src files changed since (repository.py, approach_memory.py, state.py, candidate_selector.py, executor.py, scheduler.py; +37/-75) are refactors. Evidence for urban s42 200t: the pair_spy run at 08e37394c (pairs_head_08e37394c/run, one src line apart from b63b86b11: legality.py) and the q56 head arm at e4566e7c4 (giveup_v2/head/run) have byte-identical pairs.json (sha256 6acdc2ec8c37...) and identical events.jsonl (1989 events, event_id and run_id removed). The other cells were not re-measured.

## Files Changed
Code: src/core/approach_memory.py, src/engine/tactical_approach.py, src/content/pursuit_settings.py (new); state.py (the task's hashed form is now `approach_memory.canonical_task`), update_models/body.py, patches.py, checkpoint_fields.py, content/{schema,repository,matrix}.py, reflex_id.py, legality.py, candidate_selector.py, executor.py, worker_logic.py, scheduler.py, tactical.py. Data: data/content/movement/pursuit_settings.yaml. Docs: intentional_divergences 2.270/2.271, ch02, ch04, kernel.md, tactical_contract.md, entities.md, content_usage_matrix.md, parity_ledger/combat_movement.yaml, mechanism_verification_view.md; registries/mechanisms.yaml. Tests: test_held_pursuit_redecided.py, test_pursuit_settings.py (new); canonical_reference, checkpoint group fields, completeness pin, true-map allowlist, senses-night pin, the kernel_runs.jsonl characterization fixture, and the callers of `unengaged_adjacent_hostile` / `_entity_move_updates`. Full list: `git diff --stat b18564299..HEAD`.

## Completion Summary
Implemented. A held ENTITY_MOVE pursuit is woken every 10 ticks; closing moves are remembered; an unclosed approach on a quarry in motion is a bravery-weighted seeded draw (press on, or `AWAIT_QUARRY`); one reach predicate serves legality, completion and the decision-32 wake. Acceptance: longest no-hit diagonal 188/190/189 -> 11/13/20 ticks, hits 0 -> 4/3/5 (the original "cadence + one brain turn" AC amended by rpg-planner). SimQ: 5 cells newly not PASS (traced/untraced/observed labels in the PR body); contract completions above current main on every key, below pre-#1133 on three (TCK-20261215-CONTRACT-COMPLETIONS-STAY-BELOW-PRE-1133-AFTER-THE-HELD-PURSUIT-FIX). Give-up counters: measured, no change. Known gaps: actual give-ups not measured; urban s123 500t COMBAT/PROGRESSION drop untraced; stochastic tail ~1 in 64; latent TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER.
Observation, untraced and pre-existing: pairs 15<->30 (50 ticks, 126-175) and 17<->21 (34 ticks, 126-159) stand still diagonal with 0-2 hits, identical on main and head. Not this lock; no ticket yet (rpg-planner).
