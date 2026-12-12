---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS
phase: done
date: 2026-12-12
tags: []
---

# TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS

## Title
The graded SURVIVAL pillar scores hunger, meals and need deaths, and the gate and reports read the event data

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
PR C of TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER, scope items 4-7 (rpg-planner, 2026-12-12). PR B (#1102) added the events; nothing scores them yet.

## Scope
See agent-working/stored_artifacts/TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS/plan.md, as amended by the rulings under Implementation Notes.

## Out of Scope
Balance tuning of weights; shelter pressure until lodging/rest events exist; V9 required (needs lane A's starving-body slice).

## Acceptance Criteria
- A row may carry `when: {payload, in}`; an unknown key or a cause outside the cause enum is refused at load; an unmatched body_died counts toward neither score nor min_events and trips no missing-row check.
- SURVIVAL exists with profile weight 0; a zero-weight pillar counts on neither side of the overall data rule; overall (score, grade, status) is identical with and without SURVIVAL events.
- Gate report rows: deaths by cause and kind, births by source, meals per body-day, goal variety (reusing the cognition metrics), reflex counts by id ("not measured" with the flag off).
- V9 required stays out; grade anchors untouched.

## Related Tickets
- TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (parent)
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS (step 2 not landed)

## Related Docs
- docs/plans/test_architecture/reference/baseline_change_policy.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- config/simulation_quality/, src/simulation_quality/, src/observability/rpg_gate_metrics.py

## Assumptions / Open Questions
Q1-Q4 ruled; see Implementation Notes.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
The hunger, meal and death events added by #1102 score nowhere and no gate read uses them.

## Approach
A data-only table pillar with a row condition on death cause, outside the overall score until anchored; report-only rows from the run ledger.

## Revert Path
Revert the PR.

## Implementation Notes
Branch simq-survival-pillar off 27ef5e462, carrying the reflex-trace review record (b3d5af5e7, from 880541c59).

Rulings (rpg-planner, 2026-12-12):
- Q1: plain category-valued numbers now; weights step 2 converts them.
- Q2: rows, causes and weights approved; `when:` rules as in the acceptance criteria.
- Q3: ship unanchored with profile weight 0 (the anchor PR sets 1.0). A weight-0 pillar counts on neither side of `overall_has_data`; first check no existing profile has a zero weight. The anchor PR (add-pillar mode, 8 seeds) follows; testing-planner reviews the method then.
- Q4: reflex counts from `OBS_REFLEX_TRACE` (src/observability/cognition/reflex_trace.py) next to goal variety; a share only with an honest action denominator. Goal variety reuses the metrics of TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE.
- RunLedger: no per-kernel ledgers; check Kernel( callers for an interleaved pair and report one if found, else file a follow-up and a limits line.
- Fresh-eyes review before readiness.

Run data from my two dev-check runs (rule S12, filed before the clean): 111 entries under this worktree's data/runs, list /mnt/data2/rpg-measure/simq-survival-devcheck/my_data_runs_ids.txt (sha256 6b37953e8b72c478...): broker-config-test, campaign_campaign_life_arc_test_1797050828, campaign_campaign_life_arc_test_1797054822, disabled-broker, disabled-inprocess, generic_42_2_110599_0f08c34c, generic_42_2_110599_4e2d612a, generic_42_2_110599_5aae22c4, generic_42_2_110599_ff067c1c, generic_42_2_97564_11fc0317, generic_42_2_97564_35e27c24, generic_42_2_97564_8b5f0aff, generic_42_2_97564_fd3cff2e, generic_42_5_110599_83aee9ff, generic_42_5_97564_680d1be8, run_1797050240_5169_97564_b4e4fa98, run_1797050241_5169_97564_d04ba599, run_1797050250_5169_97564_fa54c361, run_1797050253_5169_97564_44b7c434, run_1797050254_5169_97564_c07e7484, run_1797050257_5169_97564_42d00ce5, run_1797050286_5169_97564_28ebff12, run_1797050286_5169_97564_4bc09c68, run_1797050455_5169_98629_7e2e7704, run_1797050461_5169_98633_57f31a0a, run_1797050471_5169_98638_dec4d7d2, run_1797050482_5169_98643_c5f2815e, run_1797050488_5169_98647_6fcd335e, run_1797050498_5169_98652_a6409ecd, run_1797050504_5169_98519_98153f9e, run_1797050517_5169_98519_d4a66078, run_1797050520_5169_98519_805c5508, run_1797050520_5169_98519_fb626e53, run_1797050531_5169_98519_6c4ae302, run_1797050533_5169_98519_34db8a11, run_1797050758_4242_102275_c5c368e8, run_1797050760_5169_102275_52801c99, run_1797050760_5169_102275_c9965bbf, run_1797050761_5169_102275_6107aea7, run_1797050761_5169_102275_f5a29864, run_1797050762_8937_102275_83e40f81, run_1797050791_5169_102275_c50990c7, run_1797050829_5169_102275_3106468e, run_1797050830_1499_102275_e2358ad5, run_1797050855_5169_102774_adba009c, run_1797050857_5169_102777_efed3490, run_1797050860_5169_102782_74a1730d, run_1797050863_5169_102785_85670b11, run_1797050865_5169_102788_3ea21030, run_1797050868_5169_102792_bc7b6250, run_1797050872_5169_102817_8b3f2b31, run_1797050874_5169_102817_607b5a79, run_1797050875_5169_102817_0418fbfe, run_1797050876_5169_102817_5e1b9f57, run_1797050878_5169_102817_4ccc2ed1, run_1797050879_5169_102817_ed3679f6, run_1797050880_5169_102817_97151d42, run_1797050882_5169_102817_e4fd8b14, run_1797050883_5169_102817_2ccef99a, run_1797054223_5169_110599_29a852ef, run_1797054224_5169_110599_39f72a3b, run_1797054233_5169_110599_f26cdd0b, run_1797054236_5169_110599_a49c37ae, run_1797054237_5169_110599_6bcbdc09, run_1797054240_5169_110599_d79691a8, run_1797054269_5169_110599_581d3e63, run_1797054270_5169_110599_7050f047, run_1797054447_5169_111306_24a687fe, run_1797054453_5169_111323_4068b3da, run_1797054463_5169_111332_169c366f, run_1797054473_5169_111338_882da02a, run_1797054479_5169_111367_45de25f6, run_1797054490_5169_111372_745389aa, run_1797054495_5169_111194_f604d417, run_1797054510_5169_111194_42475e9a, run_1797054512_5169_111194_c766f268, run_1797054513_5169_111194_3b97e8ae, run_1797054524_5169_111194_a92ca64e, run_1797054526_5169_111194_f6d0268f, run_1797054752_4242_115144_2e1be5ba, run_1797054754_5169_115144_120ac3d7, run_1797054754_5169_115144_570365d0, run_1797054755_5169_115144_e68b925b, run_1797054755_5169_115144_f8c47f17, run_1797054755_8937_115144_62fbb03d, run_1797054784_5169_115144_d1853015, run_1797054823_5169_115144_b497ef29, run_1797054824_1499_115144_70bf3341, run_1797054849_5169_115607_dd89745d, run_1797054851_5169_115610_c9f5703e, run_1797054854_5169_115615_681063c1, run_1797054856_5169_115618_6050de08, run_1797054859_5169_115621_c177458c, run_1797054861_5169_115624_50763749, run_1797054866_5169_115627_e9faa002, run_1797054867_5169_115627_b381415a, run_1797054868_5169_115627_7d5bd963, run_1797054870_5169_115627_9e267fba, run_1797054871_5169_115627_8b7998d3, run_1797054872_5169_115627_e49dc9dc, run_1797054874_5169_115627_4d35d914, run_1797054875_5169_115627_16fa3152, run_1797054877_5169_115627_2418a08a, sandbox_world_42_20_110599_962bfe08, sandbox_world_42_20_110599_dc613cea, sandbox_world_42_20_97564_0daccac0, sandbox_world_42_20_97564_5151dc42, sandbox_world_42_5_110599_a99c9fc9, sandbox_world_42_5_97564_a3669f2a, simq-wire-test, workers.

## Test Summary
Dev check on the uncommitted worktree (/mnt/data2/rpg-measure/simq-survival-devcheck/1212-124323; not readiness evidence): mypy 0 new; simulation_quality 614 passed, 85 skipped; unit set 2293 passed, 1 skipped, 2 pre-existing duckdb reds (test_phase9_mining); gate and observability integration 154 passed; architecture 273 passed; code-health OK. The first run (1212-113700) failed on the change and on expectations it moved; all fixed. rpg-planner accepted the moved expectations (pillar counts, SURVIVAL default weight 0).

## Files Changed
- config/simulation_quality/pillars.yaml, scoring_weights.yaml
- src/simulation_quality/: pillars.py, weights.py, quality_report.py, scorers/table.py, scorers/__init__.py
- src/observability/: run_ledger.py, rpg_gate_metrics.py
- tools/rpg_measure/cognition_metrics.py, README.md
- tests (simulation_quality, unit/observability, integration/observability, tools), docs (scoring contract, guide, event ledger, observability contract, starvation_watch)
- tickets/todos/TCK-20261212-A-SCENARIO-RESTORE-WIPES-THE-RUNNING-ENGINES-OBSERVER-LEDGERS

## Completion Summary
The report rows exist only in the per-seed JSON documents, not in the gate report. `meal_eaten` and `body_died` being INFO (dropped under PRESSURE/DEGRADED) is recorded on the parent ticket as must-settle before the anchor change.
Review fixes (fresh-eyes review of 8dd18b379): a traced run with no firing reads a measured zero; a zero-weight pillar raises no alert; `when` takes `in` only; the add-a-pillar step no longer says to write a profile weight; real extractor events and the report-row exclusion are tested.

SURVIVAL is a graded table pillar with overall weight 0 (no grade anchors yet); rows may filter by death cause; the gate writes report-only rows; the cognition metrics count reflex firings. Older gate baselines read stale (the metric module is in the harness hash; V9 had already done that) and stale never turns the gate job red (rpg_gate_report.py verdict, inspected; unit gate tests green). Not done: grade anchors and weight 1.0 (next change), V9 required, shelter pressure rows.
