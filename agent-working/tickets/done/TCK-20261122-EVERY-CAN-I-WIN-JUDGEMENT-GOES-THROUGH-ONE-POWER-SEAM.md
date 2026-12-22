---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM
phase: done
date: 2026-11-22
tags: []
---

# TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM

## Title
Every "can I win" judgement goes through one power-judgement seam

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R3

## Estimate
files 35; src 401+; layers 3

## Request Summary
The owner's direction (#715 7078469868, relayed by lead-planner-u24): "can I win" is ONE power-judgement component, the observer's estimate of the opponent's power from observation, inspection or memory, with no quick inline comparisons.

Step B (TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN) adds the seam `judge_power(observer, other, state) -> PowerJudgement` and uses it. Two known callers bypass it today (a read-only fact from the ubuntu side):
1. CONFLICT-03's hunting/wariness appraisal (the PREDATION/WARY `can_overcome`, src/engine/appraisal.py);
2. src/…/tactical_threat.py:93-94, which compares `apparent_power()` directly (OUTMATCHED), bypassing `OpponentPerceptionService` (src/domains/combat_engagement/perception.py).

rpg-designer (2026-11-22): moving them changes hunting, wariness and flight in every world, which moves the PREDATION/WARY and OUTMATCHED hashes. So it is its own ticket, with its own measurement and disclosure.

## Scope
1. Route both callers through `judge_power`. Remove them from Step B's source-test allow-list, so the list is empty.
2. Decide, with rpg-designer at plan time, whether `judge_power` v2 reads OpponentPerceptionService's observation and memory (basis OBSERVED / REMEMBERED) in this ticket or a later one.
3. Measure the behaviour change: a pre-registered before/after on hunting, wariness and flight counts, with its own S9. Disclose the hash change, and add a divergence entry if behaviour changes.

## Out of Scope
- The seam's introduction (Step B).
- Declared fight dispositions (decision 62).

## Acceptance Criteria
1. No inline power comparison remains anywhere (a source test with an empty allow-list).
2. The measured change is reported and ruled by rpg-designer; the Bible, parity and divergence are updated.

## Related Tickets
- TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN (adds the seam; this ticket follows it)
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS

## Related Docs
- docs/world_rules/ (CONFLICT-03, AGENCY-07); docs/mechanics/02_combat_laws.md; docs/mechanics/04_strategic_cognition.md (perception)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/appraisal.py; tactical_threat.py:93-94; src/domains/combat_engagement/perception.py

## Assumptions / Open Questions
- The exact path of tactical_threat.py is to be confirmed at investigation (cited as relayed).

## Durable state, lifecycle and clocks
OpponentModel memory already exists. This ticket adds no new durable state unless v2 is chosen; then the plan names it.

## Problem
Several "can I win" reads (CONFLICT-03 hunting and wariness appraisal, tactical_threat OUTMATCHED, faction and avoid paths) compared power inline instead of asking one judge, so the estimate could differ between callers and bypass what the observer perceives.

## Approach
Added judge_power(observer, other, state) as the one power-judgement seam, bound under combat_engagement; every caller now asks it, the source test's allow-list is empty, power bands live in data/content/strategy/power_settings.yaml. Behaviour change measured (q213), ruled by rpg-planner, pins moved with disclosure.

## Revert Path
Revert the squash commit. It removes the seam and settings file, restores the inline comparisons, and the pinned fixtures (kernel_runs.jsonl, three corpus anchors) go back with it; no durable state was added.

## Implementation Notes
- 2026-12-20 (rpg-planner): this ticket is M1 item 2 PR2 and closes with it. All of S2 of the designer's build order (every can-I-win read, empty-allow-list source test), D1-D3 and the perceived= contract of TCK-20261217 (stored plan.md "PR2 open decisions"), the judge_power binding under combat_engagement, docs and parity, one measurement. KindExperience is PR3 with its own design-fit.

- Step 1, `access_audit/declarations.py` `combat_engagement` pin is now ('entities','tick'): world_time still read via select_candidate(state=) -> appraisal is_night; outside the entry-only scan (rpg-planner ruling 2026-12-21).
- Step 1 kit (q156) green. Pre-existing, not from step 1: `test_hunting_kill_to_meat.py::test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at` XPASS (also in q154, hashes equal).

## Test Summary
- Touched domains' unit tests, tests/architecture, mypy and the code-health gate green at head (kit q221, merge-head); mypy 0 new.
- Final small kit q226 (head c6fb35dd1): test_kernel_run_output_stays_out_of_data_runs alone 4 passed; test_event_extractor_characterization 12 passed; test_corpus_diversity whole file 98 passed; faction pin 45 passed; 0 failed.
- Known parallel-only flakes (V5, kernel_run_output) tracked under TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS.

## Files Changed
142 files vs origin/main (src/engine, src/domains/combat_engagement, tests/unit, docs/mechanics, docs/parity_ledger, tools/rpg_measure, corpus fixtures, monitoring shards). Full list: `git diff --stat origin/main...HEAD`.

## Completion Summary

- Behaviour (seam effect, by design, rpg-planner ruling 2026-12-21): a badly wounded body counts one band lower, so it no longer rates a small herd as prey (test_low_hp_retreat_gate).
- Every can-I-win read now goes through judge_power; the source test's allow-list is empty (AC1). Measured change reported to rpg-planner (q213): tick wall +5.5/+56.6/+6.4% (flag ticket TCK-20261221-THE-POWER-SEAM-CALLERS-RAISE-TICK-WALL-TIME-UP-TO-57-PERCENT), B4 not met (wolf still xfail), 13 new people>people kill pairs, PROGRESSION S->A crowded_frontier s42.
- Pin moves: kernel_runs 195 of 400 keys (all lifecycle_full_coverage_world); two corpus anchors and urban_political s42 SOCIAL re-pinned (owner #1093 7930588448; spread measured on head only).
