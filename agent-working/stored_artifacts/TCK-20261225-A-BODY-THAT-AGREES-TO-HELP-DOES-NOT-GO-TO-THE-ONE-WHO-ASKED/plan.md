---
status: active
layer: world
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: open
date: 2026-12-25
tags: []
---

# Plan: a helper that agrees takes on the asker's task

Under SOC-05 the helper is never sent to the asker. Facts: investigation.md. Review: design_fit_review.md (FIT). Both conditions are met on main 99015241e.

## Order and reliance

Scored brain PR 2, then the partner PR (TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS), then this. A need PR only if the one-day count shows a cause to fix. Recheck the walk, the generic branch and the re-pointing below after PR 2.

The partner PR builds, and this relies on: the re-ask rule (somebody new, or the same after one day; the 15-tick pause goes); one live agreement per task (helpers per task in data, 1); `ContractTask(kind, target)` on `ContractState.task`; the one candidate filter in `PartnerCandidateProvider.get_candidates`, before the cap of five.

## The record

| | content |
|---|---|
| agreement | the RECRUITMENT `ContractState`, on the asker only; it alone settles |
| task value | `ContractTask(kind, target, place)`: this appends `place`, with its own `FIELD_RULES` row. Tasks are compared only through the partner PR's `task_key(task) -> (kind, target)` (`src/core/ask_memory.py`), never by record equality |
| helper's entry | `StrategicComponent.agreed_tasks[agreement_id]` = `AgreedTask(agreement_id, asker_id, task, accepted_tick, until_tick)` |
| not a second agreement | no status, settles nothing, may be out of date |
| several | one per pair; the helper works for the oldest (`accepted_tick`, then id) |
| persistence | appended last; serialiser, `FIELD_RULES` in `checkpoint_fields.py`, fingerprint, `StrategicUpdate` add/remove and merge, `patches.py`, inspection view; left out of the canonical dict while empty |
| not reused | leads decay and are evicted, a danger report is for attacks, an area search for fixed things |
| later users | guild and paid work at a place, guard at a post; not escort, whose place moves with a body |

A copy on each side would settle twice. A project installed at acceptance would skip goal choice.

## Telling

- A body can be told, and told again, only when it perceives the asker by the existing sight rules and both are alive and awake, whatever the trust. No speech range.
- An asker already in a band makes no offer (until PR B).
- The place is decided before a partner is chosen. It comes from the asker's own objective (a position, a node or building id, coordinates; for a body the asker's sighting, else the objective's `target_position`), else the need's own place (guide: `navigation.target`), else there is no offer. Never a live position. `rest_here`, `blocker_congestion` and a bare `town_center` or `wolf_den` give no offer.
- No offer from an objective that is itself an agreed task.

## The helper's walk

The scorer offers a goal of its own `GoalKind`, taken up by the generic branch: a walk to the told place, target id `agreed:<agreement id>`, **no** `target_entity_id`. The end is read from the objective, as `is_report_objective` does; `contract_objective_outcome` stays for LOAN. A moved place reaches the running project through `_target_position_moves`. Once there, the helper's own fight scoring decides: no duty to attack, no exception to the brain's weighing. Utility numbers go to data here.

## Lifecycle

| event | agreement (asker) | helper's entry and project |
|---|---|---|
| offered / not accepted in 10 ticks | OFFERED / removed | none |
| accepted, helper can no longer be told | stays OFFERED and lapses, never ACTIVE without an entry | none |
| accepted, helper can still be told | ACTIVE, expiry +100 | written, until = expiry |
| asker tells: same key, new place | unchanged | place updated, project re-pointed |
| asker tells: no live project holds the key | unchanged | task over, never re-pointed to another one: removed; project RESOLVED |
| a live project of the asker (ACTIVE or SUSPENDED, `LIVE_PROJECT_STATUSES`) still holds the key | unchanged | entry stays; told place stays while that project is paused |
| helper arrives, asker there or not | unchanged: stays to its end (**accepted limit**: the pair stays blocked and both get FULFILLED even if nothing was done) | removed; project RESOLVED, after it has looked |
| until reached | FULFILLED, once to both | removed; project RESOLVED |
| a party dead or missing (checked before expiry) | CANCELLED next tick, no consequences (new transition ACTIVE to CANCELLED, with a test) | asker dead: removed when the helper learns it (perceives the body), arrives or at until; project RESOLVED. Helper dead: cleared |
| asker dies, B had been asked by A | unchanged rows | B asks nobody for it; it ends at until or when B learns |

Every removed entry ends its project with the one status RESOLVED; the cause is in the phase's counters.

`AgreedTaskPhase` is the one writer of updates and removals: always on, every tick, after combat (the `DangerReportPhase` pattern), counting ends by cause. `CooperationPhase` (flagged) only takes on.

## PR A, one behaviour

1. `HelpNeed` carries its place; `select_for_own_needs` decides the place before the partner; `map_decision` puts it on the task.
2. The candidate filter gains two reasons: cannot be told; a live record between the two, either direction.
3. `CooperationPhase` takes the task on at acceptance.
4. `ContractLifecyclePhase`: CANCELLED on death.
5. `AgreedTaskPhase`, the scorer, the outcome predicate, the re-pointing; `PartnerCandidateProvider` counts agreed tasks in availability.
6. `SocialContractGoalScorer` skips RECRUITMENT; LOAN unchanged.
7. Own commit: remove `apply_leadership_influence`. It fires only on the asker, as a second candidate with no `target_pos` that can displace its real project.
8. The asker leads a band it starts. Closes TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.

**PR B (split off):** offers from an asker already in a band, and joining that band. A `GroupRecord` is bound to one contract and never rebound, so what keeps a joined helper in needs its own design. In A such an asker makes no offer. If that removes most offers, PR B follows at once. The PR body says how long bands last after the agreement ends.

## Seams

| function | called by |
|---|---|
| `task_as_told(state, asker, agreement: ContractState) -> Optional[ContractTask]` (a live project of the asker holds the key: the current place if that project is current and gives one, else the told one; none holds it: None) | `AgreedTaskPhase` |
| `can_be_told(state, asker, other) -> bool` | candidate filter, take-on, `AgreedTaskPhase` |
| `take_on_task(agreement_id, asker_id, task: ContractTask, tick, until) -> StrategicUpdate` | `CooperationPhase` |
| `AgreedTaskPhase.apply(state, update) -> StateUpdate` | pipeline |
| `current_agreed_task(entity, tick) -> Optional[AgreedTask]` | the scorer |
| `agreed_task_outcome(hero, state, project, objective)` | `objective_outcome` |

Modules: the record, `take_on_task`, `current_agreed_task` and `is_agreed_task_objective` are pure, in `src/core/agreed_task.py`. `can_be_told`, `task_as_told` and `AgreedTaskPhase` are in `src/engine/agreed_task_phase.py`. The scorer and `agreed_task_outcome` are in `src/ai/goals/agreed_task.py` and read the engine, as `report_answer.py` reads `danger_reports.py`. `told_place(state, asker, needs)` stays private to cooperation, for making the offer. No new upward import into `src/ai/goals`, no new systems-to-engine import.

## Counts (before the partner PR)

One world, `frontier_living_world` seed 42, 1,000 ticks: 769 offers, 147 pairs; combat support need 645, a named-enemy task 104; 34 offers have only a bare `town_center` or `wolf_den`. No offer repeats every tick (one unexpired offer per asker); at most 10 accepted per pair per 1,000 ticks; the number is measured with A. The probe runs again after the partner PR and also counts: offers that only trust allowed (PR body), offers from an asker in a band, and how often the leadership candidate wins today.

## Out of scope and closing notes

Bands for hunting, journeys or guarding; help-need thresholds; refusal. Follow-up "help that travels to a body" (hurt or loaded asker with nowhere to go, `rest_here`). Some `town_center` objectives have no position (detour is the candidate path); rpg-implementer-ubuntu-3 owns that search.

## Bible and ledger

Chapter 07: the told task, telling range and the end on death; SOC-05 unchanged. Ledger and divergences at the milestone.

## Recheck on main 99015241e (rpg-planner-ubuntu, 2026-12-26; wins over the text above)

- All names the plan relies on are on main: `ContractTask(kind, target)`, `task_key`, `helpers_per_task`, the ask memory, the one candidate filter, `_target_position_moves`, `report_outcome`, `DangerReportPhase`.
- **Never the asker's own place.** A `rest_here` objective now carries a `target_position` (the asker's own tile). It must still give no offer: exclude it by its target id, not by a missing position. The search, seek-work and own-land steps have a real place and count with their present position.
- **Full project places (#1438).** A helper with no free place does not get the goal; its entry stays until its end. Nothing special is built for it.
- **Errands (#1424).** An errand's place is a place like any other; the act (`errand_act`) is not told: the helper walks there and its own scoring decides.
- **Counts dropped.** The probe that was to run again is not run (#1093 8024911069: one real-kernel scenario per behaviour PR).
- **Quests PR 2** (u24, not merged) will add an `identity_target` to `ProjectState` and move a record's walk with it. If it is on main before step 3, use it for the moved place instead of a new row in `_target_position_moves`.

## Worker steps, one PR

1. The record, the pure module, persistence. No behaviour changes.
2. The told place, the filter, the take-on, `AgreedTaskPhase`, CANCELLED on death.
3. The scorer, the outcome, the re-pointing, `SocialContractGoalScorer` without RECRUITMENT, the removal of `apply_leadership_influence` (own commit), the scenes, the docs.

Between steps 2 and 3 a helper holds an entry nobody acts on; the branch is not merged there.
