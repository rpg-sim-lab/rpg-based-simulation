---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP
phase: done
date: 2026-11-30
tags: [cognition, combat]
---

# TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP

## Title
A hostile that stepped closer once and then stands still or sleeps within 4 tiles keeps "acting on" the subject for as long as neither moves, so a pressing need can be held back, the wake is skipped and the pair counts as engaged

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30. HARD, M1 (rpg-designer, drafts/rpg-designer-3b-ownjob-stage1-read.md 42ba67f0; FC-1). Reproduced: EXECUTED, spied, FIX a6500f95e (stage 1, S9 #715 7271650718).

The own-job count on #1024 (PERC-02b): 216 episodes (crowded_frontier 92, frontier_living_world 124, urban_political 0; seed 42, 5000 t), four of them 100 ticks or longer: 321, 131, 211 and 141 t. List: /mnt/data2/rpg-measure/perceived_decisions_stage0/designer_followup/ and designer_followup_fc1_episodes.txt (e6a8b40f). Most are 1 t.

Cause (INSPECTED on a6500f95e by the designer and rpg-planner): `closed_the_distance` (src/engine/tactical_threat.py:109) reads only `last_position`, which is written by a step or a swap and not cleared when a body stands still. 3b put closing back through `hostile_acts_on` / `need_yields`, and `is_engaged` (hostility.py) and the THREATENING and TARGETED terms read `coming_for`, so a still or sleeping closer counts as acting.

Why it's HARD: it breaks a user-confirmed law, not a number. Memo row 88 (TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE: closing is sticky, "no longer hold back an escalated need") and divergence 2.211's own line ("a hostile that stands still and has not struck is not acting"). It is NOT shown that a meal was lost: no starvation death in any cell and V3 = 0 in 15 of 15 cells.

Overlap scan: search_docs (last_position, closed the distance, hostile acts on) and the todos found TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE (done; the law), and TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT (HELD; one real step by a passer-by). Neither covers a still or sleeping closer.

## Scope
1. The rule: closing is an act only while recent. `closed_the_distance(other, subject, tick)` is True only when today's test holds AND `other.navigation.last_moved_tick` is not None AND 0 <= tick - last_moved_tick <= W. W is a data value beside `engagement_hold_ticks` (`closing_recent_ticks: 10`, equal to the brain cadence and the hit window), load-validated >= 1 like its neighbour. One function covers coming_for, hostile_acts_on, need_yields, is_engaged, THREATENING and TARGETED.
2. **Before building:** list every live caller that passes no tick, to the designer through rpg-planner; none may lose a reading silently. With no tick, closing is not read (today: read unbounded).
3. Tests, each failing on main where it's the changed behaviour: (1) a hostile that closed and stood longer than W isn't acting, engaged, THREATENING or TARGETED; (2) exactly W and W + 1; (3) asleep after a close, not acting; (4) a live mover closing every step still acts; (5) a hit within its window still acts after the closing lapses; (6) last_moved_tick None; (7) the decision-32 wake returns for an adjacent still hostile.
4. Docs: ch04, divergence 2.211 (closing is bounded) and 2.89, the parity rows that cite coming_for or acting; a limits line for the yield displacement (it stamps last_moved_tick but not last_position; SKIPPABLE).

## Out of Scope
- `_is_closing` (AGENCY-07's CLOSING flight term): sticky before 3b, row 88 keeps it for flight; its stickiness is a note only.
- The one-step passer-by (TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT).

## Acceptance Criteria
- The tests above; the full gate (unit, integration, architecture, mechanic_scenarios, the checkpoint/digest tests by name); a moved gate pin goes to the designer first; a repin is an owner ask.
- The own job: the kit's FC-1 counter, unchanged (af253219's, or its successor with an approved sha), crowded_frontier and frontier_living_world s42 x 5000 t: rows = 0, H1 and the other bars as before, need_yields True > 0. Any W other than 10 needs the designer's new definition. It's its own S9.
- Expected effect, not a bar: holds lift beside a resting still hostile; the 2-tick wake returns beside a still hostile. Either can move a world's trajectory.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024, 3b), TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE, TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT
- TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET (parked)

## Related Docs
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md 2.89, 2.211, docs/engine/contracts/tactical_contract.md

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-3b-ownjob-stage1-read.md (42ba67f0), rpg-designer-3b-ownjob-definition-merged.md (96f5edca)
- agent-working/stored_artifacts/TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP/ (plan.md, investigation.md, test_plan.md: written before the build; the plan was followed, with the changes in Implementation Notes)
- .claude/handover/drafts/rpg-designer-closing-recent-caller-rulings.md (f8a5b984), rpg-designer-fc1-extractor-pin-read.md (9d6ebf11), rpg-designer-fc1-ownjob-read.md (fc0a6105)
- Evidence on /mnt/data2/rpg-measure/: closing_focused/ (red/green runs, fork/ records), perceived_decisions_stage0/out_smoke_fc1 and out_stage1_fc1 (the own job)

## Related Code Areas
- src/engine/tactical_threat.py (closed_the_distance, coming_for, hostile_acts_on, need_yields), src/engine/hostility.py (is_engaged), src/engine/appraisal.py, src/engine/engagement_hold.py (the data value's neighbour), data/content/strategy/engagement_settings.yaml

## Assumptions / Open Questions
- Its place in M1 order is the owner's. 

## Durable state, lifecycle and clocks
- No new state; it reads `last_moved_tick`, which exists. A new data value (`closing_recent_ticks`) is part of the catalog fingerprint.

## Implementation Notes
Built to the designer's rulings (f8a5b984). `closed_the_distance(other, subject, tick)` now needs the other's `last_moved_tick` within `closing_recent_ticks` (data, `engagement_settings.yaml`, 10, load-checked beside `engagement_hold_ticks`) of the tick; `tick` is required with no default; None, or a body that never stepped, reads not closing. One function covers `coming_for`, `hostile_acts_on`, `need_yields`, `is_engaged`, THREATENING and TARGETED. `_is_closing` (the CLOSING flight term) is unchanged. The first change set ran on 56b538ac6; two later commits changed formatting and docs only.
Fixtures: the files that scene a closing step were re-stamped with `last_moved_tick` and given a tick as setup; no expected value, parametrize row or assertion changed. The one non-stamp edit: the schema-refusal rows of test_engagement_hold also pass `closing_recent_ticks=10` (without it they would raise on the missing field and pass for the wrong reason).
The moved pin: tests/fixtures/event_extractor_characterization/kernel_runs.jsonl, lifecycle_full_coverage_world:42, calls 107 to 199 (93 rows, 277 pinned (row, config) outputs), regenerated with the owner's yes (#715 7274626361) by `python -m tests.unit.observability.extractor_characterization.kernel_scenario lifecycle_full_coverage_world 42 200` (hash seed 0); rows 0-106, dungeon_crawl:42 and the unit corpus fixture are byte-identical; the new rows equal the branch's recorded rows (07432ecd). Designer read 9d6ebf11: the recency mutant gives main's outputs back at all 201 states; the first state fork is T = 76 (entity 45, navigation and task; lost pair subject 45 / other 5, age 16), and the moved rows come from the second fork at call 108 (body 43, THREATENING).
Findings filed, not fixed: TCK-20261130-A-BODY-FLEEING-ONE-HOSTILE-DOES-NOT-COUNT-A-STILL-ONE-WHEN-CHOOSING-ITS-DIRECTION (held, post-M1) and TCK-20261130-A-HELD-TARGET-ENDS-UNPERCEIVED-AFTER-IT-HIT-THE-SUBJECT-BECAUSE-THE-TWO-QUERIES-DISAGREE (FC-2's one crowded row; post-M1).

## Test Summary
Result: unit 3 failed, 11966 passed (the 2 characterization ids that the repin then fixed, and the known flake test_live_anomaly_worker.py::test_worker_lifecycle_in_process, TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN); integration 1148 passed, 2 xfailed; architecture 262 passed; mechanic_scenarios 149 passed, 2 xfailed; checkpoint/digest 276 passed; wiring 2 + 13 passed; registry 85 passed; targeted rerun on the final code 2133 passed, 3 skipped; own job: FC-1 rows 0 in all three worlds.
Executed (rpg-implementer, 2026-11-30), filter "not slow and not extra_slow" unless stated, real git worktree, 3G cap, one process; outputs in /mnt/data2/rpg-measure/closing_focused/:
- Red arm: the new tests take three arguments, so main itself was NOT run; a copy of the branch with the recency check changed to `return True` (the old behaviour, same signature) gave 7 failed and 5 passed on the new file (the 5 are the rows that must not change). The same mutant passes the characterization ids and matches main at every one of 201 states.
- Green: focused set 222 passed; tests/unit/engine 1698 passed, 3 skipped; ai + tactical + strategic 1357 passed; mechanic_scenarios 150 passed, 2 xfailed; content and provenance-manifest readers 550 passed (the 24 committed manifests did not red).
- Full gate on the real worktree: as in the Result line. The unit chunk ran on b4610c57a; later chunks on 371392fbd; after the repin the characterization file gave 12 passed; the final targeted rerun (the characterization file, tests/unit/engine, tests/unit/content, test_engagement_hold, the new file, test_generate_registry) on 42aafc81c: 2133 passed, 3 skipped, 5 deselected.
- Static: mypy clean against the baseline; import contracts 17 kept, 0 broken; code-health OK on the final head (the first run failed on one ruff I001 in behavior_consumers.py that my longer import line caused; wrapped and fixed; the remaining new/worse items are report-only jscpd duplicates in files this change does not touch).
- Earlier archive-only reds (14 make-target, git and exec-bit tests) were artifacts of a git-archive tree; they pass in a real worktree (22 passed). 9 slow corpus-diversity grade tests are red on main c6a437959 too (9 failed, same messages), so not this change's.
- Own job (S9 #715 7275336663, kit af253219 unchanged, FIX tree a fresh archive of 42aafc81c, seed 42, 5000 t): crowded_frontier, frontier_living_world and urban_political: FC-1 rows 0, episodes 0, need_yields True 387 / 159 / 14; H1, PN, PX, PH, PI and the other bars pass; designer recount (fc0a6105): PASS in all three worlds.
- Gaps: see the Completion Summary.

## Files Changed
- src: src/engine/tactical_threat.py (closed_the_distance, hostile_acts_on, coming_for), src/engine/engagement_hold.py (closing_recent_ticks), src/engine/behavior_consumers.py, src/engine/hostility.py (docstring), src/content/schema.py, src/content/matrix.py
- data: data/content/strategy/engagement_settings.yaml (closing_recent_ticks: 10)
- tests: tests/unit/engine/test_closing_is_an_act_only_while_recent.py (new); test_appraisal, test_engagement_hold, test_coming_for_reads_only_observables, test_acting_hostile_is_an_act_not_a_state, test_safety_retreat_needs_present_threat, test_engaged_adjacent_hostile_takes_no_stored_step, test_notice_unengaged_hostile, test_rest_in_place; tests/unit/strategic/test_retreat_ends_with_its_threat.py; tests/unit/ai/test_need_scorers.py; tests/unit/tactical/test_surv07_precedence_grid.py; tests/mechanic_scenarios/test_decision32_notice_and_decide.py; the pinned fixture tests/fixtures/event_extractor_characterization/kernel_runs.jsonl (93 rows, owner #715 7274626361)
- docs: docs/guidelines/intentional_divergences.md (2.253; 2.211 and 2.89 amended), docs/mechanics/04_strategic_cognition.md, docs/mechanics/content_usage_matrix.md, docs/world_rules/knowledge-agency/perception.md, docs/engine/known_limitations.md, docs/parity_ledger/strategic_cognition.yaml (STRAT-362), registries/mechanisms.yaml (tactical_decision), docs/brainstorm/mechanism_*_view.md
- agent-working: this ticket, its stored artifacts, monitoring shards, REGISTRY

## Completion Summary
A closing step is now an act only while recent: a hostile that closed and then stands still or sleeps stops acting on the subject, stops engaging the pair and stops being "coming for" it, after `closing_recent_ticks` (10) ticks of its last move; a hit inside its window still acts. In the own job the FC-1 stale-closing counter reads 0 in all three worlds where stage 1 read 220 and 322 rows in the first two, and need_yields stays above 0 (the rule is not vacuous).
Known gaps: (1) the counter's bar is near-true by construction with W = 10; it shows the wiring, and its bite is stage 1's own rows plus the return-True mutant. (2) is_engaged and THREATENING are not counted by the kit. (3) The PERF ratios (0.559, 1.161, 0.579) are against another tree (163cc20eb) and are a flag only, not attributed to this change. (4) The flight effect of (iii) is reported, not attributed (flee episodes crowded 38 to 108, frontier 338 to 344 with FLEE_THREAT flat; one run per arm, forked worlds). (5) FC-2's one crowded row is filed post-M1 (TCK-20261130-A-HELD-TARGET-ENDS-UNPERCEIVED-AFTER-IT-HIT-THE-SUBJECT-BECAUSE-THE-TWO-QUERIES-DISAGREE). (6) The still-hostile-in-direction case is filed post-M1 (TCK-20261130-A-BODY-FLEEING-ONE-HOSTILE-DOES-NOT-COUNT-A-STILL-ONE-WHEN-CHOOSING-ITS-DIRECTION). (7) The red arm used a mutant, not main, because main cannot take the required argument. (8) FC-3's rows (16, 16 and 6) are unclassified in this run. (9) A known flake in the unit chunk and 9 slow grade reds that also fail on main. The knowledge-index step was not run.
