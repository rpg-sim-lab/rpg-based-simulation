---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER
phase: done
date: 2026-12-26
tags: [combat, cognition]
---

# TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER

## Title
A tie is enough to stand for one's side against the reported attacker

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 11; src <100; layers 1

## Request Summary
rpg-designer ruling of 2026-12-26: against the body a live report names as having struck its side, while perceiving it, a body that is at least its equal strikes. Its own PR; it needs neither the wait action nor the report renewal.

## Scope
`SIDE_ATTACKER` and `may_start_on` through one shared "at least equal" question; tests.

## Out of Scope
`can_overcome`, hunting, the report factor `cannot_win_factor`, own company (PR #1405), the wait action.

## Acceptance Criteria
- [x] Three guards, an attacker one band up that struck a townsman: they strike (proven with a wolf one band above each guard, not a bear; the control is one guard alone)
- [x] One weaker guard does not strike. "Waits in view" is not proven: there is no wait action yet, only "no blow" shows
- [x] The same attacker having struck nobody: no attack
- [x] A raider that could eat the defender, at a tie: strikes
- [x] A small animal with help value 0 at a tie: does not open; reported to rpg-designer 2026-12-29

## Related Tickets
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Related Docs
- `docs/mechanics/04_strategic_cognition.md` ("Defending one's own side")
- `docs/guidelines/intentional_divergences.md` (2.328)
- `docs/world_rules/knowledge-agency/agency-decision.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/`

## Related Code Areas
`src/engine/appraisal.py`, `src/engine/hostility.py`, `src/engine/side_defence.py`, `src/engine/decision/strike_candidates.py`

## Assumptions / Open Questions
- **For rpg-designer, before the merge:** a small animal with help value 0 gets no tie now: neither the relation nor `may_start_on`. Once hit, or when the attacker cannot eat it, it decides as before.
- A defender engaged at a tie may flee after its blow: the comparison is unchanged.
- The report walk still counts a tie as "cannot win" (`cannot_win_factor`), so a far defender may not set out.
- The top band is clamped, so two "extreme" bodies are a tie and may now stand.

## Durable state, lifecycle and clocks
None added. The tie rule lasts as long as the report it is read from.

## Problem
A body that was only the reported attacker's equal got no target and, if the attacker could eat it, was refused the first blow.

## Approach
`strong_enough_to_stand` on the one judgement, asked by the relation and by `may_start_on`. Leaves out waiting and the report factor.

## Revert Path
Revert the commit; no saved data changes.

## Implementation Notes
- `appraisal.strong_enough_to_stand` added; the relation and `may_start_on` ask it. A body with `own_side_help_weight` 0 needs to overcome, as before.
- `side_defence.perceives_attacker_of_my_side` is the one reason function; `struck_my_side` is split out of `attacked_my_side`.
- `own_side_help_weight` moved to `body_verdicts` (import cycle).
- `decide._cornered_by` renamed `_candidate_on_me`.
- Existing scenario: the two "cannot win" bodies had attack 10, a tie by kind belief; now 8, one band weaker, and the premise asserts the gap. Their claim is unchanged.
- After the fresh review (planner): the old name left in one scene, two older company scenes staged one band lower (they rested on "a tie never strikes"), `side_defence.py` added to the files the perception check scans with one listed function, unit rows for a child, a body with no archetype and a report between people, the two Bible sentences that still left the tie out.
- Parity ledger at the milestone.

## Test Summary
- Full check on a86ad3675: 7,761 passed, 8 failed, 5 expected failures, mypy clean. The eight were how scenes were staged, not the rule: bodies built without bravery are the most careful ones and hold back; a child row swapped a setting where it is not read; two attackers did not come close or could not leave.
- The scenes alone after the first repair (q1093, 670a5e770c): 96 passed, 4 failed; the four were staged so that the guard's own choice shows (the attacker is fed and starts nothing).
- Recheck on 2a54a128c5, with main in: 4,117 passed, 3 skipped, mypy clean (units of engine and entities, architecture, the five scene files that name the rule).

## Files Changed
- `src/engine/appraisal.py`
- `src/engine/hostility.py`
- `src/engine/side_defence.py`
- `src/engine/decision/strike_candidates.py`
- `tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py`
- `tests/unit/engine/test_tie_for_ones_side.py`
- `tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`
- `src/engine/body_verdicts.py`
- `src/engine/danger_reports.py`
- `src/engine/decision/decide.py`
- `tests/mechanic_scenarios/test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py`
- `tests/unit/entities/test_newborn_build.py`
- `tests/mechanic_scenarios/test_a_body_counts_its_own_companions.py`
- `tests/mechanic_scenarios/test_friends_on_the_far_side_of_an_enemy_count.py`
- `src/engine/decision/motive.py`, `src/ai/goals/scorers.py` (an import and a docstring)
- `tests/unit/engine/test_decisions_read_bodies_through_perception.py`
- `docs/mechanics/04_strategic_cognition.md`
- `docs/guidelines/intentional_divergences.md`
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/investigation.md`
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/plan.md`
- `agent-working/stored_artifacts/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER/test_plan.md`
- `agent-working/tickets/inprogress/TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER.md`

## Completion Summary
A tie now makes the reported attacker a target and lets it be struck first, for a body with a help value; `can_overcome` is unchanged. "Waits in view" has no row (no wait action). Kinds with help value 0 and children still need to be stronger.
