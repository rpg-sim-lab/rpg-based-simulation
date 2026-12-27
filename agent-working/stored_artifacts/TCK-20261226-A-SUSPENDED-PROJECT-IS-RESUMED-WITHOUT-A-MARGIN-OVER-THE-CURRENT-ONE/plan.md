---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE
date: 2026-12-27
tags: []
---

# Plan: a paused goal comes back only when it beats the running one

Read on main 1ddba4015, nothing run. Closes also TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK (the same change).

## The rule
Beside a live current project, a SUSPENDED record contests it through the switch check, exactly as a new goal does: lock, retention margin, and the need rule. On a win the check suspends the outgoing project with its clock. With no live current project the record is resumed at once, as today. The return from a finished detour is not a contest and stays as it is (with nothing current it matches any stored COMPLETED detour and takes the first paused record: older than this ticket, settled by TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES, not here).

## Why
Today `_resumed_route` resumes the record outright. Two faults follow: the margin and the lock of the running project count for nothing, so two goals of nearly equal worth change places at every crossing; and the outgoing project stays ACTIVE without being current, so it has no clock, never expires, holds a place, and its goal no longer knows it was interrupted (found on the recover ticket: a hurt body whose quest is resumed never goes on recovering).

## The change
1. `src/ai/goals/live_record_route.py`, `_resumed_route`: when `strat.current_project_id` is a live project, return the resumed record as the `orphan` (the candidate the caller weighs), never as the `update`. This is what `contest_suspended` does today for one case; the condition goes away and with it the parameter in `_resumed_route`, `_route` and `route_live_record`.
2. `src/systems/strategic_systems/intelligence.py`: the argument at the call and `passed_over`, which nothing else reads, go.
3. A `resume` that returns nothing gives no candidate and no update (today the first element of an empty list would be read).
4. **A goal that loses does not leave the running one unserved** (own commit; rpg-planner, 2026-12-27). Today a pass whose best goal loses the switch check writes nothing for the running project, so a searching body reaches its cell and stands there. After a lost contest, of a fresh goal or a paused one, the pass asks once more, for the current project's own goal: only if that goal's bid in this pass is a real one (over the floor of 20, not left out), and only an update that continues the CURRENT record is taken (next search cell, earn to meal, next round). Never a supersede, a resume or a new record; a bid for another target leaves the record as it is. One extra call, no loop to a third goal.
5. Nothing else: `orphan_switch_candidate` gives the record today's worth and a fresh lock, `evaluate_project_switch` decides and suspends the loser, `supersede_on_win` does nothing at a matching target, `_walking` already moves an orphan's walk.

## Checked against the readers
- **The need rule.** `escalated_need_takes_switch` reads `candidate.kind`; the resumed record is the candidate, so a paused retreat meets the lock as a fresh one does; a paused hunger past its onset returns past lock and margin unless a threat is present or the running project is itself a need. A row proves it.
- **Scales.** The paused record is always a `GoalKind` record with its worth on the utility scale (`same_kind` compares class and value). The RUNNING project can be an adventure route or a contract, whose score is on the small scale: there the lock protects it, the margin hardly does, and once displaced it has no way back (as with a fresh goal today). Limit, TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS; the docs do not claim the margin for them.
- **Held quests.** They are found by `identity_target` and keep their own clock while suspended. Limit until TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES lands: the live score is matched by kind, so between two held quests the running one gets the paused one's bid and is not beaten by it.
- **Committed intentions.** The switch branch marks the head intention active on a win; the direct resume did not. The new behaviour is the one a fresh goal has.
- **A lost contest.** The record stays SUSPENDED with its old clock and may expire while the other goal runs.

## Tests
- Route rows: live current project beside a SUSPENDED record gives a candidate and no update; no current project, or an ended one, gives the resume; two goal kinds.
- Decision rows, real strategic pass: under the margin the current project stays; over it the record resumes and the loser is SUSPENDED with this tick; a locked current project stays (the guild join over a running visit); a paused hunger past its onset returns past the lock, and does not under a present threat; a held quest suspended this way has its own clock.
- A resume that loses changes nothing: the paused record keeps its own `suspended_since` and its target. The capacity gate is not asked for a record that already has its place (rpg-planner, 2026-12-27).
- The running project goes on: a search goes from cell to cell while a rival bids best and loses, once a fresh rival, once a paused one; and the current goal bids for another target: the record stays as it is.
- Kernel scene, two kinds of body (a person and another): two goals whose worth crosses by less than the margin several times: at most one change of the current project. Its control is today's code: more changes (number in the report). Controls in the scene: the current goal ends, and the paused one resumes at the next choice; the paused goal gets more than the margin ahead, and the body goes back.

## Docs
Divergence 2.322 (class Bug Fix; 2.143's "existing behaviour" of the direct resume ends), and `docs/mechanics/04_strategic_cognition.md`: the line on a goal picked because a higher one was left out becomes the general rule, and the "Resume is unchanged" line names the switch check.

## SimQ
No new event: the end `SUSPENSION_EXPIRED` and the project changes are recorded already; the worker confirms by name.

## Watch
Goal changes per body per day and `SUSPENSION_EXPIRED` ends per day. Wrong if: the dropped goals are mostly half-done work (gathering, a walk to a shop); then the 200 ticks are the number to look at, not the margin.

## Out of scope
The switch check itself, the margin's size, the 200 ticks, which project a finished detour returns to.

## Deviations
- **A goal suspended in this tick stays suspended** (found by the review of the finished code; rpg-planner, 2026-12-27). A won flight or strike stages the suspension of the current project before the goal pass, whose view overlays only an ENDED project, so it still read the record as current and `current_goal_goes_on` (or an older won retarget) wrote it `ACTIVE` again: `ACTIVE`, not current, no clock. `behind_suspension` (`goal_end.py`) drops those writes and their objective id. The view is left as it is, so a project cannot be paused and resumed in one tick.
- **The end's cause is in the event** (rpg-planner, 2026-12-27): `commitment_abandoned` from the shaper carries `project_kind` and `ended_by`. The rollback path is unchanged (no test holds the two paths equal). The event is not sent for a body under 20% health.
