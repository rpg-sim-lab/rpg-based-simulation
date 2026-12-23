---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED
phase: done
date: 2026-12-21
tags: []
---

# TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED

## Title
R3b: role-name privileges and dead role branches are removed (item 6 stage R3b, the rows that do not wait on item 8)

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 18; src 1-150; layers 4

## Request Summary
Stage R3b of item 6 stage R3, split off TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES the same way R3a was. Picked by rpg-planner (u24) as ubuntu's second M1 item (owner #1093 7921032607 A); dispatch text #634 7921346425, which this ticket transcribes. Rows come from the item 6 inventory (lane B commit 6a8df6a39, `agent-working/staging_artifacts/TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES/investigation.md`, the R3 table and the U rows); categories are rpg-designer's accepted mapping (sha 7610da24). No design review: the change only removes branches.

## Scope
Category 1 (privilege removal) and category 3 (dead code) rows that do not depend on item 8. Do U-01 first.
1. **U-01** `src/domains/cooperation/providers.py:118`: the int literal `role != 1` keeps a hostile SHOPKEEPER as a partner candidate. Remove the role exception; hostility decides alone. Live (`ENABLE_SOCIAL_COOPERATION` default ON).
2. **R3-06** `src/world/environment.py:83,86`: the HERO_GUILD slow near a `stronghold` (caller `movement.py:374`; inert, no stronghold writer since D71). Remove, with the `tests/unit/world/test_aura.py` fixture branch.
3. **R3-07** `src/world/calamity.py:103`: a hero death raises a calamity. `apply_calamity_consequences` has no caller; remove it (record the grep and its output).
4. **R3-09** `src/domains/adventure/scoring.py:252-255`: every non-HERO's quest benefit x0.5 (the `else` of :229). Remove the halving. Live.
5. **R3-14** `src/systems/world_systems/routine.py:119,121,125`: the SHOPKEEPER, HERO and GUARD routine boosts. Remove. Live (re-verify the spec's "match no goal" claim and record what you find).
6. **R3-15** `src/core/builder.py:709`: a child leans to combat when both parents are HERO. Remove. Live on births.
7. **R3-24** `src/domains/perception/filter.py:84`: `signal.kind` "HERO"/"MONSTER" is never produced. Delete.
8. **U-02** `src/domains/cooperation/providers.py:140` and `src/domains/cooperation/evaluators.py:195`: the hidden 20-gold SHOPKEEPER hireling cost. Remove.
9. **U-03 and U-04** `src/domains/adventure/scoring.py:194,199`: the GUARD patrol and SHOPKEEPER trade-route boosts (dead: directives are None). Delete.
10. **U-09** `src/content_semantics/role.py:65,72,79`: `is_combatant`, `is_civilian` and `is_worker` have no caller in `src/`. Delete.
11. The name-branch probe rows for these sites close in the same change (ratchet down). Edits to `tests/architecture/**` go through testing-planner, which owns that path.
12. Bible, parity ledger and `docs/guidelines/intentional_divergences.md` updated for the live rows (1, 4, 5, 6, 8), next free divergence number on main at commit time.

## Out of Scope
- Every category-2 re-ground.
- Every row tied to item 8 stage 8a: R3-08, R3-10, R3-11, R3-12, R3-13, R3-16 to R3-21, U-05 to U-08.
- R3-03 (its own ticket).
- R3-22, R3-23 and R3-25 (allowlist rows with reasons).
- Lane A's files, which this ticket must not touch: `src/engine/tactical.py`, `src/engine/power_judgement.py`, `src/engine/body_verdicts.py`, `src/domains/combat_engagement/*`.

## Acceptance Criteria
- None of the 10 sites above branches on a role or kind name; the dead functions are gone, with no-caller evidence recorded.
- A hostile SHOPKEEPER is never a partner candidate (test); no occupation adds a hidden hireling cost (test).
- Quest benefit, routine weights and the birth lean do not depend on HERO, SHOPKEEPER or GUARD (a test per live row).
- Probe allowlist rows for these sites are removed.
- Before the PR, one BEHAVIOUR kit on the ubuntu host (hashes, hunger rows, predation pairs, SimQ k0, @slow of the touched domains), slot asked of the lead first. SimQ moves are re-pinned in this PR, attributed treatment-minus-CONTROL.

## Related Tickets
- Parent: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (rpg-planner adds the split note on its next filings commit).
- Sibling: TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF (R3a, merged #1185).
- Runs beside: TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH (8b). No src overlap at 8b head 0da13323d; both may edit `tests/unit/core/test_occupation_field.py`'s reader allowlist, so the second to land merges the other.

## Related Docs
- `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md` (R3)
- `docs/plans/systemic_world/m1_kernel_spec_item_8.md` (the R3 rows it cites)
- `docs/mechanics/07_social_political_dynamics.md` (cooperation), `docs/mechanics/04_strategic_cognition.md` (routine, quest scoring)

## Related Stored Artifacts
- Item 6 inventory: commit 6a8df6a39, investigation.md (the R3 and U tables)

## Related Code Areas
src/domains/cooperation/, src/domains/adventure/scoring.py, src/systems/world_systems/routine.py, src/core/builder.py, src/world/environment.py, src/world/calamity.py, src/domains/perception/filter.py, src/content_semantics/role.py

## Assumptions / Open Questions
- Row questions go to rpg-planner [d2ea9e] directly (owner #1093 7921032607 B); record the answers here.
- R3-07 is category 2 in the inventory ("subject of standing: none yet, so remove"); it is in scope as dispatched.

## Durable state, lifecycle and clocks
No new durable state. Removes branches only.

## Problem
Ten sites still branch on a role or kind name: four give a live privilege or penalty (hostile shopkeeper partner, non-HERO quest halving, routine boosts, HERO birth lean, hidden hireling cost), the rest are dead code.

## Approach
Delete each branch so the shared rule decides; one commit per row group; tests per live row; one behaviour kit before the PR.

## Revert Path
Revert the PR; no data or schema change.

## Implementation Notes
- rpg-planner answers (2026-12-22): Q1 delete R3-07 and its pin; Q2 keep cost_gold/HIRE_SUPPORT; Q3 remove HERO's +10 (the spec's "match no goal" is false for HERO + QUEST: live change); Q4 the halving only (R3-08, R3-10 still read HERO).
- testing-planner said yes (relayed by the lead via rpg-planner, 2026-12-22) to the tests/architecture deletions: 17 allowlist rows and test_calamity_intensity_producer_unwired.py, on condition each src removal is in this PR. No line is added under tests/architecture.
- Gap (rpg-planner, 2026-12-22): world maturity advancement and the ENABLE_REPRODUCTION_MAGICAL_DEMONIC_PATH branch, both in `CalamityService.process_world_dynamics`, have no mechanism binding. No new ticket and no new entry in this PR.
- Deleting `apply_calamity_consequences` removed the only binding on `CalamityService`; `_spawn_world_boss` is now bound under `world_boss_spawn` (completeness pins unchanged).
- Review fixes (rpg-planner, local review of ec83272d0): stale doc/parity mentions of the removed genetics parameters; the reader-less `factions` argument removed from `AdventureRouteScorer.score` and `AdventureDecisionService.decide`; a second U-02 test on `PartnerFitEvaluator`.
- Dead parity test citations (placed per rpg-planner, 2026-12-22): PROG-124 drops its two natural-creature citations (function retired, no replacement); WORLD-122 now cites the three matching births tests. WORLD-122's `v2_evidence` still names the retired `reproduction_humanoid.py`: not changed.
- Two reds seen once in a batch run at ec83272d0 (executor_equivalence_long frontier s44, pillars_table) pass run alone on the head and on base 8a9d9dec8. The cause, per-test time limits under load, is inferred: the tracebacks were dropped.

- rpg-planner ruling (2026-12-23): no SimQ anchor is edited; one re-pin on main after the landing chain (TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN). This replaces the acceptance criterion "SimQ moves are re-pinned in this PR".
- #1240 removed tests/fixtures/event_extractor_characterization/kernel_runs.jsonl; the merge keeps the delete, so this branch's 178-row re-pin (863feb055) is gone.
- Push and PR of 2026-12-23: decided by rpg-planner-ubuntu (its RULING 4), under owner rule #1045 7580614369 (planners decide pushes and PRs).

## Test Summary
Result: BEHAVIOUR kit on base d4b3f3b4c, head 3b57a3401: paired gates B and C PASS; kit tests control 33 passed 18 skipped, treatment 30 passed 18 skipped 3 failed; GitHub run 51226724297 on 3b57a3401 green.
- Known gap: 3 slow grade guards in test_corpus_diversity.py FAIL on head and pass on base (urban_political 123 500t COGNITION, urban_political 42 1000t SOCIAL, frontier_living_world 123 200t COMBAT and NARRATIVE); accepted by rpg-planner, known-red entries wait for the owner.
- Known gap: 57 of 891 SimQ rows leave their pins on head, 0 on base; no anchor is edited.
- Known gap: test_benchmark_record hardware_class FAILS on head and on control.
- Frontier living world s44 executor equivalence at 1500 ticks: passed, 443.8 s, on de5ef3c33. The 2000-tick case passed on 863feb055 in 679.4 s.
- @slow tests of the touched domains (#1093 7709730784), on de5ef3c33: 17 passed, 1 xfailed (the guild join scenario with the quest visit on, on main under its own ticket), 1710 s: tests/mechanic_scenarios 6, tests/unit/engine 5, tests/integration/kernel 7 (frontier s44 at 1500: 417.85 s here).
- tests/unit/observability/test_event_extractor_characterization.py on the merged tree: 13 passed, 60 s.

## Files Changed
- src/: cooperation providers and evaluators, adventure scoring and service, adventure_scorer, routine, builder, genetics, archetype_factory, environment, movement, calamity, displacement, vacancy, perception filter, content_semantics/role.
- docs/parity_ledger/: INFRA-246, INFRA-258, PROG-124, SOC-260, SOC-283, STRAT-118, STRAT-228, FACTION-DIR-001, WORLD-029, WORLD-060, WORLD-063, WORLD-084, WORLD-105, WORLD-121, WORLD-122, WORLD-DISPLACE-001.
- docs/guidelines/intentional_divergences.md 2.285; docs/mechanics ch01, ch04, ch05, ch07, adventure_routing_contract; three docs/world contracts; environment.md; registries/mechanisms.yaml and its views.
- tests/: per-row tests; the architecture deletions testing-planner agreed; executor_equivalence_long frontier s44 2000 -> 1500 (test id ...-s44-2000t -> ...-s44-1500t).

## Completion Summary
The role-name and dead role branches of R3b are removed: occupation and kind names no longer give a partner, hire cost, quest, routine or birth privilege.
The one live cause of behaviour change traced is the removed 20-coin hire cost and 0.4 poor penalty for role 1.
