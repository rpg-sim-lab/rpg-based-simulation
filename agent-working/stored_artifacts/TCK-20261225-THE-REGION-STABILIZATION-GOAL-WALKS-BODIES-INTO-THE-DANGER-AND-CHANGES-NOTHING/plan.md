---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING
artifact_type: plan
tags: [cognition]
---

# Plan — the region stabilization goal is retired

Evidence: `investigation.md` (main `d09cf3f55`, read, not run). Code starts after PR #1334 is merged. No replacement goal.

## Steps

1. **End an old save's record.** In `src/core/strategic.py`: add `ProjectEnd.GOAL_RETIRED` (ABANDONED) and have the expiry pass (`expire_suspended`, or a sibling `suspension_expiry_update` calls) also end every live record (ACTIVE or SUSPENDED) of a retired kind through `end_record`. `suspension_expiry_update` already clears the current project when it ends ABANDONED, so the body chooses in the same pass. No new line in `intelligence.py`. `ProjectKind.STABILIZE` stays, marked load-only: a checkpoint pickles the enum by value, so removing it breaks the load.
2. **Remove the goal.** The scorer file and its registration; the materialization branch in `intelligence.py` (about 35 lines) and the comments naming it; `GoalKind.REGION_STABILIZATION` with its row in `data/content/strategy/activity_settings.yaml` (one commit: the loader needs an exact match); `compute_danger_urgency` and `interpret_regional_danger` (no other production caller). Keep `DirectiveKind.STABILIZE`, the trauma concern and the other `EventInterpreter` methods.
3. **Follow the removals.** Code-health and tuning-literal rows of the deleted code; the mutation baseline file list that names the deleted materialization test; `registries/mechanisms.yaml` `event_interpretation` (its only production caller goes); docstrings naming the scorer (need_pull, occupation_change_scorer).
4. **Docs.** Chapter 04, lines 98, 115-155 (section 2a becomes two lines: no such goal today; a future one needs a cause the body knows of as its target, and an end when the cause is gone or the body gives up), 311, 324-326, 334-336, 863-865, 885-896. Parity rows and the divergence note wait for the milestone (ticket).
5. **Tests.**
   - Delete the scorer tests, the materialization tests of this goal and `TestStrategicPivotOnDanger`.
   - The two lock-and-interrupt rows test a general rule: check it is covered elsewhere, else re-express them with `SOCIAL_CONTRACT`.
   - `test_need_pull.py`: same laws, harvesting as the mild example.
   - `test_enum_drift.py`: keep one row, `ProjectKind("stabilize")` still resolves.
   - `test_project_end_record.py`: the `ProjectEnd` set gains one value.
   - New unit rows: a live ACTIVE and a live SUSPENDED stabilize record end `GOAL_RETIRED`; an ended one is untouched; a live record of another kind is untouched (control).
6. **Real-kernel scenario** (default flags, active hours), one file:
   - a `town_council` townsperson in a 2.5 hazard, off-centre, with a known harvest node away from the centre: it takes the harvest and does not walk to the centre;
   - a `goblin_warband` goblin at the edge of `goblin_camp_edge` (3.0 natural terrain), no hostile in view: it holds no stabilize project and does not close on the centre. By reading, with no needs it may hold no project at all; the scenario records what it does and the PR body says it;
   - an old save: a body holding a live stabilize project goes through `ScenarioCheckpointer` save and restore, then ticks: the record is ended and another goal is held.
   - **Control:** a deleted scorer cannot be switched back on, so the same file runs in the host kit on an archive of main; the first two cases must fail there (the body walks to the centre). Result recorded in the ticket.

## PR body

- No body gets this goal. A saved body that holds it has the record ended (ABANDONED, `GOAL_RETIRED`) on its next goal pass and chooses again; the record stays in its project list. Its stored walk target is not cleared and the next choice overwrites it; a body whose next goal has no place may finish that walk once.
- Goblins, orcs and wolves on hazardous home land are no longer pulled to its centre and held there: they roam and act more, and meetings and fights may shift.
- It does not claim the land deaths stop (cite the ticket's table; no new measurement).
- Under Review notes: `Watch: goblins, orcs and wolves roam and fight more, and nobody walks into a dangerous region to stabilise it. Wrong if: any body still holds a stabilise goal, or people die to them in several worlds far more than the day before.` No bracket part unless a real event type or `record:<kind>` says exactly that.

## Open points for rpg-planner

1. Step 1 keeps the retired kind named in production code (load support). The other way, a post-unpickle edit, writes frozen records outside the apply path. I propose step 1.
2. Parity rows STRAT-066 and STRAT-131 (P0) and STRAT-255 cite tests this deletes. The only check of `test_path` I found runs on demand. Leave them for the milestone, as the ticket says, or repoint them now?
3. A new `ProjectEnd` value on a saved record: does this need the plan-stage design review?

## Overlap

`tactical.py` is not touched. `intelligence.py`: no shared hunk with #1334.

## Acceptance criteria

AC1: step 2 (open point 1). AC2: step 1 and the old-save case. AC3: step 6. AC4: PR body.

## Deviations

- Step 1: `expire_suspended` itself ends the retired records (no sibling function); the set is `RETIRED_PROJECT_KINDS`.
- Open points (rpg-planner): step 1's way is taken, no post-unpickle edit; parity rows are not edited.
- Step 3: the mechanism completeness pin `unbound_files` also moved, 284 -> 283 (the deleted scorer was cited by no mechanism).
- Step 6: each compiled body is alone in its world, with no building or node except the townsperson's one known `iron_vein`.

