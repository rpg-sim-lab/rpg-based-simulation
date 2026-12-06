---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK
phase: done
date: 2026-11-17
tags: []
---

# TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK

## Title
The SimQ COGNITION scorer counts decision_divergence_detected once per tick, so one stale cause reads as an S or A grade

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by lane D's Read A: event_shapers.py:913-935 emits decision_divergence_detected on every tick where the top concern is a DANGER above 0.7 while the current project is non-survival, and the COGNITION scorer adds +5 per event. One stale concern held for about 100 ticks produced an S/A grade on simq_routing_test s42 (500t and 1000t), from no data. That grade can anchor nothing until this is fixed (rpg-designer).

Filed by rpg-planner during M1 Phase 1 (owner #715 6936893143: deeper issues found now are filed and fixed in Phase 3 unless they are hard errors). rpg-designer ruled the class.

## Scope
1. Count the divergence per episode (one cause, one run of ticks) or rate-normalise it.
2. Re-read the affected corpus anchors.
3. (Added 2026-12-05, owner #1045 7436251301 item 3; rpg-designer ruling, inspected at 183db2e9c.) Make the emitter and the scorer agree on one meaning. The emitter fires when a body acts against its own top danger (a non-survival project under a DANGER concern above 0.7); CognitionScorer scores it as positive subjective_divergence ("entities in same region diverged on route choice"). Either score it as a warning tag or rename and re-score it so both mean the same thing. Gate it per episode, as decision_diverged_by_belief already does with DivergenceEpisodes.started.
4. Note: CognitionScorer.score is called twice per event. The grade is counted once, so it is unaffected, but the scorer holds state (_omniscience_fired, the dormant flag); check that the double call has no effect there.

## Out of Scope
- Any change in Phase 1 unless it is found to be a hard error.
- The behaviour half: loop_detected while a body keeps a non-survival project under high danger is a behaviour question for the held cognition rework, not this scorer ticket (owner 7436251301).

## Acceptance Criteria
- A sustained single-cause divergence counts once per episode, or is normalised, with a test.
- The simq_routing COGNITION anchors are re-read under the fix.
- Emitter and scorer agree on the event's meaning, with a test that a body acting against its top danger is not scored as positive divergence.
- The known-red entries this ticket owns (simq_routing_test s42 500t and 1000t COGNITION, urban_political s123 500t COGNITION; owner 7436251301) are removed once the re-run and re-anchor land.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK/ (plan.md, investigation.md, test_plan.md)

## Related Code Areas
- as named in the Request Summary

## Assumptions / Open Questions
- Known-red entries (testing-planner, checked against main 19043cc2b, 2026-12-05): no shadowing. UP123's EXIT-CODE-2 entry matches only its 1000t social_economy id, and the three COGNITION ids resolve to nothing today. Two pins assert that simq_routing_test s42 COGNITION stays unowned (the 11-23 no-owner pin and test_real_file_owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_id). Exempting them is a separate owner ask, which testing-planner sends via the lead.
- Line numbers are from the M1 Phase 1 branches on 2026-11-17; re-check before acting.

## Problem
decision_divergence_detected fired on every tick a body kept non-survival work under a DANGER concern above 0.7, and CognitionScorer scored each one as +5 subjective_divergence. One stale concern held for about 100 ticks read as an S/A COGNITION grade, and the emitter and the scorer gave the event two different meanings.

## Approach
Both emitters (the live StrategyShaper and the rollback lead extractor) share one helper, against_top_danger(), and one run-scoped episode gate, DivergenceEpisodes.against_danger_started(), so the event fires once per episode. CognitionScorer scores it as the warning acted_against_top_danger (-2.0, pre-registered, owner #1045 7440331693); subjective_divergence stays as a reserved key. A before/after re-run of the 3 COGNITION corpus tests measured the effect.

## Revert Path
Revert the fix commit c6fb5ff10: the emitters go back to per-tick emission and the scorer to +5 subjective_divergence; the characterization fixture and the 6 test expectations revert with it. Separately, revert the known-red owner move in tools/test_architecture/slow_known_reds.yaml and its pin. The re-run kit under tools/rpg_measure/ is evidence only, and nothing imports it.

## Implementation Notes
- Binding M1 rule: species reads via species_of(), label reads via occupation_of(); never read `kind`.

## Test Summary
- Local set at c6fb5ff10 (owner yes #1045 7440331693): tests/unit/observability, tests/simulation_quality, tests/unit/engine, architecture/docs/integrity/static/refactor all pass; tests/tools in pieces 6654 collected = 6654 results, 6 failures read against main (4 knowledge_search host-known, registry drift from the then-uncommitted ticket move, one load-timing hook test that passes 3/3 on main and on the branch); code-health OK; import contracts 17 kept 0 broken.
- Cognition re-run, GO #1045 7440503088, one launch from kit 760830fe4 (2026-12-05 22:32-22:37), sealed `/data/vboxuser/cognition-rerun/out/SHA256SUMS` sha256 67cbca66e52b0de4c69b77e23b1f8be559946d0121ae9210e2c0f7dcb5509582, STATUS OK: preflight 0 FAIL of 40 checks, 6 arms rc=0 with both controls PASS, both trees EQUAL at the end. Each arm called its tree's own test; every anchor is `no-data` (below_min_events) at both shas, so all six FAIL with "pillar gained data". Only COGNITION differs between the arms of a test, and only the decision_divergence_detected count moves (77->3, 77->3, 100->2); every other pillar is equal. The fix moves the three cells from A to C; all stay at or above min_events 3. No anchor proposed here: the anchors are rpg-planner's ruling.
- Anchor ruling (rpg-planner #1045 7440618538 item 3): keep the no-data anchors; no re-anchor to C. The remaining episodes are the never-removed danger concern itself, and simq_routing sits exactly at min_events 3. The 3 tests stay known-red, owner moved to TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS (owner #1045 7441663650, testing-planner draft 7441644020); tests/unit/tools/test_slow_regression_report.py 68 passed after the move.
- Close-time pre-push set: see the PR head report to rpg-planner.

| test | arm | verdict | COGNITION (min_events 3) | decision_divergence_detected | acted_against_top_danger | subjective_divergence |
|---|---|---|---|---|---|---|
| simq_routing_test s42 500t | before 19043cc2b | FAIL | scored: A, 77 events, raw 385, norm 1.2184 | 77 | 0 | 77 |
| simq_routing_test s42 500t | after c6fb5ff10 | FAIL | scored: C, 3 events, raw -6, norm -0.0203 | 3 | 3 | 0 |
| simq_routing_test s42 1000t | before | FAIL | scored: A, 77 events, raw 385, norm 1.2184 | 77 | 0 | 77 |
| simq_routing_test s42 1000t | after | FAIL | scored: C, 3 events, raw -6, norm -0.0203 | 3 | 3 | 0 |
| urban_political s123 500t | before | FAIL | scored: A, 103 events, raw 504, norm 1.7622 | 100 | 0 | 100 |
| urban_political s123 500t | after | FAIL | scored: C, 5 events, raw 0, norm 0.0 | 2 | 2 | 0 |

## Files Changed
- src/observability/divergence_episode.py, src/observability/event_shapers.py, src/observability/extraction/leads.py, src/simulation_quality/scorers/cognition.py
- config/simulation_quality/scoring_weights.yaml
- docs/simulation_quality/quality_scoring_contract.md, docs/simulation_quality/event_type_coverage.md, docs/parity_ledger/strategic_cognition.yaml (STRAT-242), docs/parity_ledger/infrastructure.yaml (INFRA-240)
- tests: test_cognition_scorer.py, test_event_shapers_strategy.py, test_event_extractor_information2.py, test_event_extractor_characterization.py, extractor_characterization/recorder_plugin.py, fixtures/event_extractor_characterization/unit_corpus.jsonl, tests/tools/test_cognition_rerun_kit.py, tests/unit/tools/test_slow_regression_report.py
- tools/rpg_measure/cognition_rerun_{launch.sh,tally_spy.py,summary.py,manifest.json}
- tools/test_architecture/slow_known_reds.yaml (3 entries' owner moved)
- agent-working/tickets/todos/TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS.md (one AC added)

## Completion Summary
Done. decision_divergence_detected fires once per episode on both emitters and is scored as the warning acted_against_top_danger (-2.0); emitter and scorer now mean the same thing, with tests for both paths and for the scorer.
- AC 1 (once per episode, with a test): met. AC 2 (anchors re-read under the fix): met by the sealed re-run (67cbca66): A to C on all three cells. AC 3 (emitter and scorer agree, with a test): met.
- AC 4 (remove the known-red entries once re-run and re-anchor land): superseded by the anchor ruling (no re-anchor; rpg-planner 7440618538 item 3). The entries are not removed; their owner moved to the concern-lifecycle ticket, which gained the re-read AC (owner #1045 7441663650). This ticket owns no known-red entry now.
- Scope 4 (double score call): the two CognitionScorer instances are the Kernel's in-process QualityHub and calibrate_simq's replay hub; each scores each event once, and every pillar doubles the same way. Reported to rpg-planner for the SimQ normaliser ticket; not fixed here.
