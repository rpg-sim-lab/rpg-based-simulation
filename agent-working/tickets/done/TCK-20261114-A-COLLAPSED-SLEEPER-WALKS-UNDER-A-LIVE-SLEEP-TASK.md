---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261114-A-COLLAPSED-SLEEPER-WALKS-UNDER-A-LIVE-SLEEP-TASK
phase: done
date: 2026-11-14
tags: []
---

# TCK-20261114-A-COLLAPSED-SLEEPER-WALKS-UNDER-A-LIVE-SLEEP-TASK

## Title
A collapsed sleeper with a live SLEEP task walks, under HOLD, to a MOVE_TO target

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by the HOLD spy (TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP, finding (b), lane A 2026-11-14). In frontier_marches s42 (5000t), 12 HOLD steps were taken by collapse-class subjects whose SLEEP task was still live (status hold_task_live), branch target_set_no_move_task, target written by a MOVE_TO intent at src/engine/intent/action_intent.py:137. They provoked no OA. They passed the 10x HOLD price only through the reroute rung (TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK). The collapse law (divergence 2.105 / SURV-02 amendment, decision 41; 2.115 "a collapse holds until below the collapse line") says a collapsed subject stays where it stands.

Designer (rpg-designer, 2026-11-14, session message): P2, breaks the collapse law; the open question is who issues the action_intent.py:137 MOVE_TO to a collapsed sleeper.

## Scope
1. Read-only first: name the issuer of the MOVE_TO to a collapsed sleeper (call site, decision source, cadence), from the HOLD cell rows and code; count such intents per world.
2. Designer rules the meaning and fix shape after the read.

## Out of Scope
- HOLD lifecycle (HOLD ticket); the reroute bypass (reroute ticket).

## Acceptance Criteria
- Issuer named with evidence; designer ruling recorded; then fix or close per ruling.

## Related Tickets
- TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP (found by)
- TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK (12 fm rows shared)
- TCK-20261011-HUNGER-WAKES-A-SLEEPER, TCK-20261009-SLEEP-DEBT-WEAKENS-THEN-COLLAPSES-THE-SUBJECT-WHERE-IT-STANDS-NO-HP-LOSS

## Related Docs
- docs/guidelines/intentional_divergences.md 2.105, 2.115
- docs/mechanics/04_strategic_cognition.md (Standing Needs Escalate)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/briefs/hold-cells-report.md (off-repo)

## Related Code Areas
- src/engine/intent/action_intent.py:137 (MOVE_TO), src/engine/sleep_debt.py:71 (collapse HOLD writer)

## Assumptions / Open Questions
- Who issues the MOVE_TO?

## Implementation Notes
- 2026-11-15 (rpg-planner): the read-only read is done (owner #715 6873147440; lane C; a code read plus the existing HOLD rows, no run).
  - The issuer: a held sleeper's need-wake (scheduler.py:79-82, cadence 10). must_collapse returns the collapse only while debt >= 98, so once the sleep has lowered the debt the pass runs on to pursue_objective (tactical.py:331/:336), then _other_objective_step (tactical_objective.py:93-102, within 1.0 tile), then ObjectiveIntentResolver MOVE_TO, then action_intent.py:127-139, which writes a bare target_set under the live SLEEP task.
  - fm s42: 33 of 33 collapse HOLD calls follow this chain, and 12 of them stepped. crowded: 0.
- rpg-designer's scope (2026-11-15, no spy needed): while an action task is live (the HOLD fix's shared `hold_mode.action_task_is_live`), the MOVE_TO adapter writes no navigation target. A woken sleeper with no open way keeps sleeping; an open food way still ends the sleep through its own typed task (2.115). The objective's kind doesn't matter.
  - Sequenced after the HOLD fix lands, because it reuses that helper.
  - Measured: collapse live-SLEEP steps fm 12 -> 0 expected, plus the death bar. A Bug Fix divergence beside 2.115, and a parity row for the MOVE_TO adapter.
  - Disclosed: the 0.5-tile stored targets (40,82.5) and (87.5,50) are unexplained, and harmless once no step is taken.
  - Dispatch is its own owner ask.
- 2026-12-25 (rpg-implementer, under TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD): a probe on main counted 73 moves while a body held SLEEP or REST, written by the objective walk (`_walk_to`), not the MOVE_TO adapter named above. That ticket's rule acts at the tactical step, on both walk returns, so it covers the objective walk and this ticket's 1.0-tile MOVE_TO source: a walk off the body's own tile ends the sleep after a wake and is not taken before it (1 move left on the wake tick on an earlier head, 0 on the later one). The frontier_marches collapse rows above were not re-measured. rpg-planner decides whether this ticket closes.
- 2026-12-28 (rpg-planner): closes as covered. The rule of TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD (a step that walks keeps no sleep) acts on both walk returns, which include the one named here. The frontier_marches rows were not measured again; a sleeper seen walking in a daily batch reopens the question.

## Test Summary
- `tests/unit/engine/test_a_walk_step_ends_a_held_sleep.py` (of the covering ticket).
## Files Changed
None.
## Completion Summary
No change of its own: another ticket already ended walking under a live sleep.
