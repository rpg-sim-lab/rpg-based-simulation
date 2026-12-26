---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS
artifact_type: plan
tags: [cognition]
date: 2026-12-27
---

# Implementation Plan — TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS

## Summary
One function leaves one record with its own clock out of the count of places; goal admission and both trims use it, and the hall keeps the full count. One sitting of 90 minutes. Lands before the plan of TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES.

Line numbers are of commit a702cf33b. Today every body has 3 places (see `investigation.md`), so every scene stages its own limit.

## Steps

### Step 1 — one count, used by the trims
**Files:** `src/core/strategic.py`
**Change:** Above `live_projects_in_the_trim` (:659) add `counted_projects(projects, current_project_id=None)`: the live projects less ONE whose `runs_own_clock` (:516) is true. Which one: the current project if it is such a record, else the newest by `(created_tick, id)`. Ask only `runs_own_clock`, never the class or the kind.
In `live_projects_in_the_trim`, start from `counted_projects(projects, current_project_id)` instead of `live_projects(projects)`; the hunger and sleep rule stays. Both trims (`detour.py:162-261`, `capacity_enforcement.py:91`) already pass the current id, so they need no edit.
**Do NOT touch:** `has_project_capacity`, `expire_suspended`, `detour.py`, `capacity_enforcement.py`.
**Verify:** the unit rows for `counted_projects` and the trim.

### Step 2 — admission reads the same count
**Files:** `src/core/strategic.py`, `src/systems/strategic_systems/intelligence.py`, `src/ai/goals/scorers.py`
**Change:** Add `can_start_a_goal(projects, max_active_projects, current_project_id=None)`: `len(counted_projects(...)) < max_active_projects`. Use it at `intelligence.py:1282` and `scorers.py:414`, with `strat.current_project_id`. It does not leave out the hunger and sleep projects; those count for admission as they do today.
`has_project_capacity` (:678) keeps the full count and its one remaining caller, `quest_offer.py:61`. Say in its docstring that the hall uses it so that a body does not collect quests.
**Do NOT touch:** the pick loop (`intelligence.py:1283-1299`), `needs_a_new_place`, `quest_offer.py`.
**Verify:** `test_project_capacity_counts_live_projects.py`, `test_guild_need_scorer.py`, `test_guild_quest_record.py`. In `test_current_project_keeps_live_score.py:118,125` the patched name becomes `can_start_a_goal`.

### Step 3 — the scene file
**Files:** `tests/mechanic_scenarios/test_a_held_quest_takes_no_place.py`
**Change:** the scenes of `test_plan.md`. The control switches off only the exemption.
**Verify:** the file is green, and each control shows the old behaviour.

### Step 4 — documents
**Files and change:**
- `docs/mechanics/04_strategic_cognition.md` :250-262: the rule, which record is exempt, the hall's full count, two held quests. :269: remove the known limit from #1443.
- `docs/simulation/quest_contract.md`: "Who is offered a quest" and the limits.
- `docs/guidelines/intentional_divergences.md`: entry **2.316**, class Bug Fix, with the scene file as its verification.
- `registries/mechanisms.yaml`: the note of `cognition_capacity_fatigue` names the new functions. Do not add a verdict that no scene observed.

The parity ledger is updated once per milestone; leave it. Run `make knowledge-index-update` after the edits.

## Differences in behaviour
| Case | Before | After |
|---|---|---|
| Quest held, limit otherwise free | the quest takes a place | one more goal can start |
| Quest suspended, over the limit | can be trimmed with no end | stays until done, paid or past its deadline |
| Hall, body at its limit | no quest | no quest |
| Two held quests | both count | one counts and can be trimmed |
| No quest held | as is | the same |

## Scope Guards
The capacity formula and its missing caller (TCK-20261027-HUNGER-CAPACITY-DERIVATION-...), `quest_hold_max`, plans, `identity_target` and record names, the detour trim's stale current id.

## Dependency Map
Step 2 needs 1; step 3 needs both; step 4 last. #1443 must be merged first. The goal-names-record plan edits near `core:521` and `intelligence.py:1282` later; it keeps `runs_own_clock`, so nothing here changes with it.

## Acceptance Criteria Map
| Criterion | Step | Test |
|---|---|---|
| Walks to its quarry and takes up the fight | 1, 2 | scene 1 |
| Still holds the quest after the trim and goes back | 1 | scene 2 |
| No second quest at one place | 2 (full count kept) | unit row in `test_guild_quest_record.py` |
| No quest: as before | 1, 2 | unit rows; existing files unedited except the renamed patch |

## Anti-Drift Notes
- Do not leave the needs out of admission: a body with no quest would gain places.
- `Watch: a body with a held hunt takes up the fight when it sees its quarry. Wrong if: a body holds two quests from a hall, or a held quest disappears with no end.`
- **Design fit:** no new record and no new state. The rule asks a property of the record, so a plan step with its own clock is covered without an edit.

## Unresolved Questions (for rpg-planner)
1. **Control wording.** The ticket's control ("the same record as a plain project") also removes the pursuit. This plan uses the identical record with the exemption off. Please confirm and correct criteria 1 and 2.
2. **Request Summary.** "Two places, one when hungry" is not true in play; it is 3. Please correct the ticket text.

## Planner's rulings, 2026-12-27
Accepted. The order is held quest, minds per kind, then part 2 of TCK-20261027 (connecting the formula, with its own count and an owner notice), all before slice 6. The criterion on holding more projects moved to that part 2. The control with the exemption switched off, the 2 to 10 point range and the proposed words are confirmed; the line numbers are re-read at the start.
