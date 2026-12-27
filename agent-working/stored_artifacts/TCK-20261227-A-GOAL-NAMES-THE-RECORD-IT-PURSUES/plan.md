---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES
artifact_type: plan
tags: [cognition]
date: 2026-12-27
---

# Implementation Plan — TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES

## Summary
A goal score can carry the id of the record it pursues. Routing, the capacity check and the live score then use that id, and a lookup by kind no longer returns a quest. A detour goes back to the project suspended on the tick the detour was made. Two ends get a typed reason, and two readers of things nobody writes are removed. No stored field is added.

Base: main with quests PR 2 (a702cf33b); all line numbers are from it. Two steps, one 90-minute sitting each, one PR. Tests and commands: `test_plan.md`.

Short names: `core` = `src/core/strategic.py`, `route` = `src/ai/goals/live_record_route.py`, `intel` = `src/systems/strategic_systems/intelligence.py`.

## Steps

### Step 1 — A goal names its record; a detour returns to what it interrupted
**Files (8 in src):** `core`, `src/core/models/quests.py`, `src/ai/goals/base.py`, `src/ai/goals/quest_scorer.py`, `route`, `src/systems/strategic_systems/goal_end.py`, `src/systems/strategic_systems/detour.py`, `intel`

**Change:**
1. `base.py:36` `GoalScore`: add as the last field `project_id: Optional[str] = None`, "the live record this goal pursues, set by a scorer that already holds it".
2. `quest_scorer.py:45`: add `project_id=quest.id`. Keep `target_id=quest.id`; the winner test and the trace need a target.
3. `core:521` and `quests.py:61`: replace the property `identity_target` with `named_only -> bool`, "only a goal that names this record takes it up or ends it". False on `ProjectState`, True on `QuestState`.
4. `core:554` `same_kind_record`: in the current-project test and in the `live` list, leave out records with `named_only`.
5. `core:570` `project_target_matches`: delete the identity branch (`:573-574`) and its docstring sentence.
6. `route:251`: replace `_named_or_kind_record` with `pursued_record(entity, score)`. With a `project_id`, return that record; if it is missing or not live, raise `ValueError` naming the body, the kind and the id (a scorer bug, like the second end in `end_record`). Without one, return `same_kind_record(...)`.
   - Use it in `_route:282` and in `needs_a_new_place:205`.
   - In `_route:283`, a named record always matches: `matches = existing is not None and (best_candidate.project_id is not None or project_target_matches(...))`.
7. `route:221-248`: `walk_at` drops its identity test and keeps the `target_pos is None` test. `route_live_record` calls `_walking` only when `best_candidate.project_id is not None`; `_walking` drops its own identity test.
8. `core:711` `live_current_score`: take the first score that belongs to the current project. A score with a `project_id` belongs only to that id. One without belongs by kind, and never to a `named_only` project. Add `project_id` to the `LiveScore` protocol (`:683`).
9. `goal_end.py:76` `_repeats`: after the id test, return False when either record is `named_only`.
10. `detour.py`: add the pure function `interrupted_by_a_done_detour(strategic) -> Optional[Tuple[ProjectState, ProjectState]]`, giving (detour, interrupted project).
    - Detours looked at: the current project if it is a COMPLETED detour; with no current project, every COMPLETED detour, newest `created_tick` first (ties by id). Any other current project gives None.
    - Interrupted project: the SUSPENDED one whose `suspended_since == detour.created_tick`. Return the first pair found, else None.
11. `intel:1037-1072`: use it. With a pair, resolve that detour's blockers and resume that project, returning the same update as today. With None, go on to the rest of the pass.

**Do NOT touch:** `evaluate_project_switch` (source hash pinned), `resume_project`, `suspend_record`, `runs_own_clock`, `supersede_on_win`, `_held_harvest_score` (it reads the current project's kind; PR 2 looks at it).
**Verify:** step 1 tests in `test_plan.md`, both scenes included.

### Step 2 — Typed ends, removals, docs
**Files (4 in src):** `core`, `intel`, `src/domains/adventure/scoring.py`, `src/domains/adventure/schema.py`

**As built:** main already ends the backoff with `REJECTED_OUT` (divergence 2.307), so items 1 and 2 add no `INTENTS_REJECTED`; only the blocker stamp was added there.

**Change:**
1. `core:40` `ProjectEnd`: add `INTENTS_REJECTED` with the docstring line "(ABANDONED): every act the body tried for this project was refused, `_MAX_CONSECUTIVE_REJECTIONS` passes in a row". Widen `PLACE_GONE`: "the place it was for is gone, no longer known, or no longer works".
2. `intel:1094`: `end_record(project, ProjectStatus.ABANDONED, ProjectEnd.INTENTS_REJECTED, current_tick)`, and add `blockers_add_or_update=ended_blocker_stamps(strat.blockers, [abandoned])` to the update. Divergence 2.214 requires the stamp at every typed end that can end a `resolve_blocker`.
3. `intel:1203`: `end_record(project, ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE, current_tick)`.
4. `intel`: delete `:88-92`, `:144-152`, `:1246-1276`, `:1442-1448` and `**extra_ci` at `:1464`; drop the `GoalScore` import if nothing else uses it.
5. `scoring.py`: delete the import (`:28`), the parameter `progression_plan` (`:67`), the block `:297-306`, the term at `:76` and `:405`, and the output at `:461`. `schema.py:72`: delete `plan_advance_bonus`.
6. `tests/architecture/tuning_literal_allowlist.yaml:367`: delete the row. Leave the frozen baseline file alone.

**Docs in the same step:**
- `docs/mechanics/04_strategic_cognition.md`: `:263` a goal that names its record, and a detour returning to the project it interrupted; `:291-378` reduce Committed Intentions to "the record exists, nothing writes or reads it for a choice", keeping the unrelated paragraphs in between; `:511`, `:522`, `:898` drop the bonus.
- `docs/simulation/domains/progression_planner_contract.md:97-127`: remove the bonus section; correct the section on `committed_intentions`.
- `docs/observability/goal_choice_trace_contract.md:79`: the flag is always false, because nothing injects such a candidate. The field stays: the row format is versioned.
- `docs/guidelines/intentional_divergences.md`: entry **2.315**, class Bug Fix, "A goal names its record, and a detour returns to what it interrupted". It amends 2.143 and lists the differences below.
- `registries/mechanisms.yaml`: in `goal_hierarchy` (`:1700`) bind `detour.py::interrupted_by_a_done_detour`. In `committed_intentions` (`:2070`) set `depends_on: []` and replace the "CONFIRMED KEEP" comment with "reader removed"; correct the matching comment at `:4005`.
- Parity ledger, only because named tests go away: `progression.yaml` PROG-112 to status `unsupported`, with `test_path` `tests/unit/domains/adventure/test_adventure_route_scoring.py` and a note that no caller ever passed a plan; `strategic_cognition.yaml:3733` drop the eight removed test names and the reader sentences.

**Do NOT touch:** `CommittedIntention`, `max_committed_intentions` and everything that stores, hashes, trims or shows them; `goal_choice_trace.py`; all of `src/domains/campaigns/`; the untyped ends in `entity_target_objective.py` and `report_answer.py`.
**Verify:** step 2 tests in `test_plan.md`.

## Differences in behaviour (put these in 2.315 and in the PR body)
| Where | Before | After |
|---|---|---|
| Body with two suspended projects, detour done | resumes the first stored | resumes the interrupted one |
| No current project, an old finished detour stored | resumes any suspended project | nothing is resumed; the goals compete |
| The interrupted project has ended meanwhile | another suspended project is resumed and the detour's blockers are marked resolved | neither; the goals compete |
| Body with two quests | the current quest can get the other quest's score | it gets only its own |
| 20 refused passes in a row | `REJECTED_OUT` and the tick, no blocker stamp | (written at close) the reason is unchanged; for a `resolve_blocker` project the blocker's quiet spell counts from this end, so the blocker can stay longer |

With no quest and no detour, only the last row applies: the same goals until a body has 20 refused passes, and a changed state hash from that end on. Removing the two readers changes nothing.

## Scope Guards
No plan, ambition or weariness record; no plan bid; no exempt place; no errand count. No change to the margin of a resumed project. No stored field, no `FieldRule`. No new src file.

## Dependency Map
Step 2 follows step 1 because both edit `intel` and `core`. Nothing else depends on order.

## Acceptance Criteria Map
| AC | Step | Test |
|---|---|---|
| 1. Another target of the same kind does not end a named record; the control does | 1 | scene 1 |
| 2. A detour returns to the project it interrupted | 1 | scene 2 and the unit rows |
| 3. No quest and no detour: same goals, or named | 1, 2 | existing routing, switch and scoring tests unchanged; the table above |

## Deviations
- Step 1 item 8 did not cover a current quest that nothing bids for: its scorer returns an unnamed 0, which never matched it, so it kept its old stored score (ruling of rpg-planner after review). `live_current_score` now gives a current `named_only` project 0 when its kind was scored and no score names it; an unnamed utility is never copied to it. Another held quest worth more from here can then take over without a margin, which is accepted.

## Anti-Drift Notes
- An untyped ABANDONED still has other sources (the target is gone, the fight is not worth it). Do not write that it means a trim.
- `ended_by` is written only by `end_record`; never set it with `replace`.
- `suspended_since == created_tick` holds only while the detour is made in the pass that suspends. Say so in the helper's docstring.
- Fix test staging only where `test_plan.md` names it. If another existing test turns red, stop and report it.
