---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES
phase: open
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES

## Title
A goal names the record it pursues, and a detour returns to what it interrupted

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 37; src 101-400; layers 4

## Request Summary
First of four pull requests of cognition slice 5 (plans that surely resume). The design review of 2026-12-27 (findings 1, 5, 10 and 11) found that a goal finds "its" project by kind, so a nearer node's bid ends the step of a plan, and that a detour resumes whichever suspended project comes first. No new record is made here.

## Scope
1. A typed `project_id` on the goal score, set by a goal that already holds its record (a held quest now, a plan step later). Routing looks at it first.
2. The lookup by kind skips a record that belongs to something else (a quest, later a plan) unless the score names it.
3. A detour resumes the project it interrupted, not the first suspended one.
4. Two untyped ends get a typed reason: twenty rejections in a row (`_MAX_CONSECUTIVE_REJECTIONS`), and a dead shop.
5. Remove the reader of `CommittedIntention` (nothing writes it; its empty hash entry stays) and the unfed `goal_queue` bonus in the scoring; the campaign record stays.

## Out of Scope
Ambition, plan and weariness records, the plan's bid, the exempt place, the errand count (the next three pull requests).

## Acceptance Criteria
- [ ] Real kernel, two kinds of record: a bid for another target of the same kind no longer ends a named record; the control without a name still supersedes.
- [ ] A body with two suspended projects returns from a detour to the one it interrupted.
- [ ] A world with no quest and no detour gives the same goals as before, or every difference is named.

## Related Tickets
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP (the slice)
- TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS
- TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE
- TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED (all of it is done here)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP/design_fit_review.md

## Related Code Areas
src/ai/goals/live_record_route.py; src/ai/goals/base.py; src/systems/strategic_systems/intelligence.py; src/systems/strategic_systems/detour.py

## Assumptions / Open Questions
Quests PR 2 is on main first: it holds the first named record.

## Durable state, lifecycle and clocks
None new. Two ends of an existing record get a typed reason.

## Problem
A goal finds its project by kind, so a record with an aim of its own is ended by any other goal of that kind.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
- 2026-12-27 (rpg-planner): plan read and approved as written (two build steps, one pull request). The two parity-ledger rows may be edited in this pull request, because the tests they name are deleted with their rule. Divergence 2.315. Start only when quests PR 2 is on main.

- Step 1 built as planned, no change to the rule. Two suspended projects with the same `suspended_since` (not reachable from the detour pass): the smaller id is resumed.
- No event added: nothing new is chosen. A change of the current project (a resume) is recorded by the cognition recorder's `PROJECT_CHANGED` diff reason; an ABANDONED record by `commitment_abandoned`; the typed `ended_by` stays on the record.
- Step 2 built. Differs from the plan in one place: main already ends the rejection backoff with `REJECTED_OUT` (divergence 2.307), so no `INTENTS_REJECTED` value was added; only the blocker stamp was missing. 2.315 and `plan.md` say so.
- A quest that ends in a pass cannot be named by its own scorer in that pass: the scorers and the routing read the same subject (a second choice reads the view with the end applied; the quest phase's deadline end is only staged, so both still see the live record). `pursued_record`'s error is unchanged.
- Ruled by rpg-planner: `tests/unit/strategic/test_occupation_change_scorer.py` no longer imports `_COMMITTED_INTENTION_ELIGIBLE_KINDS` or asserts on it (the set belonged to the removed reader; the registration test keeps its other assertions).
- A step 2 edit had joined `BlockerState.last_project_end_tick` onto the comment above it, which removed the field; it is restored.
- The frozen `tuning_literal_baseline.yaml` row for `_COMMITTED_INTENTION_BASE_UTILITY` is left as the plan says.
- Review found a regression: a current quest that nothing bids for (reward pending, quarry out of sight) kept its old stored score, because its scorer returns an unnamed 0. Repaired in `live_current_score`: a current `named_only` project whose kind was scored, with no score naming it, counts as 0.
- Repaired the `resumed` row of `test_the_project_of_this_pass_survives_the_capacity_trim_at_the_limit`: the parked project is now suspended on the detour's `created_tick`, and the row asserts that it is resumed.
- 2026-12-27: merged `54925fbf3` (search for the unknown, gather, main) and `06d52adc3` (a paused goal needs the margin to come back, 2.322). With 2.322, a score that names a paused record finds that record and it still passes the switch check; `current_goal_goes_on` takes only a score of the running record (`scores_project`, made public), which ends 2.322's limit between two held quests. New row in `test_quest_pursuit.py`.

## Test Summary
Unrun (no pytest or mypy in this step). ruff (no new finding in src; the new scene file has annotation and docstring findings like other scenario files), code health (0 new, 0 worse) and import contracts (17 kept) were run.
- New: `tests/mechanic_scenarios/test_a_goal_names_the_record_it_pursues.py` (both scenes); unit rows in the lookup, quest pursuit, live score, finished goal and detour files.
- Changed existing tests, as `test_plan.md` names them: `test_a_quest_matches_only_itself` replaced (the identity branch of `project_target_matches` is gone); `_candidate` and `test_the_goal_walks_to_the_survey_place` carry `project_id`; `test_detour_completion_and_resumption` staged with `suspended_since=50` and `created_tick=50` (a detour resumes the project suspended on its tick).

## Files Changed
`src/core/strategic.py`, `src/core/models/quests.py`, `src/ai/goals/{base,quest_scorer,live_record_route}.py`, `src/systems/strategic_systems/{goal_end,detour,intelligence}.py`; the six test files above.

Step 2: `src/core/strategic.py`, `src/systems/strategic_systems/intelligence.py`, `src/domains/adventure/{scoring,schema}.py`; `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md`, `docs/observability/goal_choice_trace_contract.md`, `docs/simulation/domains/progression_planner_contract.md`, `docs/parity_ledger/{progression,strategic_cognition}.yaml`, `registries/mechanisms.yaml`; `tests/architecture/tuning_literal_allowlist.yaml` and the test files listed in Test Summary.
- Step 2 tests, unrun: rows changed or added in `test_rejection_backoff.py` (`test_the_backoff_end_writes_no_blocker` now asserts the stamp, the rule changed), `test_project_end_sites.py`, `test_domain_8_economy.py`, `test_committed_intention_model.py`, `test_quest_pursuit.py`; plan removed from `test_scoring_dependent_bias.py` and `test_memory_informed_scoring.py`; deleted because their rule is removed: `test_committed_intention_materialization.py`, `test_scoring_plan_bonus.py`, and the committed-intention test in `test_escalated_need_takes_the_project_switch.py`.

## Completion Summary
