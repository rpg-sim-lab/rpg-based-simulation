---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN
phase: done
date: 2026-11-29
tags: [combat, lifecycle]
---

# TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN

## Title
A body killed earlier in the actions pass takes no turn and records no rejection

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 11; src under 80 lines; layers 1

## Request Summary
Filed by rpg-planner on 2026-11-29 from rpg-designer's Q2 ruling (drafts/rpg-designer-kill-final-within-tick-ruling.md, 18ce869c): "no turn for a dead body". SKIPPABLE. Queued after the movement fix.
- Today (after #1025, inspected): src/engine/pipeline_phases/actions.py:238 guards on the tick-start snapshot, so a body killed by a lower-id actor still gets its turn and is rejected TARGET_INVALID.
- The outcome is correct since 2.230, but the rejection is counted, and that pollutes the rejection and dispatch-failure measures (the K2 family).

## Scope
1. Skip the actor before legality when it's dead in the sliding state (working_entities), and don't record a rejection.
2. Optionally, add a separate skipped_dead_this_tick counter, typed and visible, not a reason string.
3. Tests: no rejection event or count for a body killed earlier in the pass, the kill still lands, and a living actor's rejection is still recorded.
4. Bible ch02 and parity next to 2.230.
5. Added 2026-11-30 (rpg-designer 4487548b, re-tagged (A) to (B), post-M1): a one-line skip in interaction_enforcement and in paid_information of a body its merged update leaves dead, by the #1027 pattern. Reproduced (executed, main 6d7b8f93c): a body killed this tick by a hit under Law 159's reset still completes its harvest, once, onto its corpse; and it can be given a lead and lose its project record. No double and no coin effect, so neither is HARD. Optional: one CORPSE row.

## Out of Scope
- Turn order.
- Other phases (the movement ticket's Q1 list).

## Acceptance Criteria
- The tests above. The S10 states that rejection counts move and by how much, on one gate cell or the characterization fixture. A pin move is an owner ask.

## Related Code Areas
- src/engine/pipeline_phases/actions.py (:236-:290)

## Assumptions / Open Questions
- Whether the skipped counter is wanted. The designer says it's optional.

## Related Tickets
- TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN (the movement fix, owner X1 #715 7256876041)
- TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK (#1025, divergence 2.230)
- overlap scan: search_docs and graphify on the same-tick kill family (see the movement ticket). Nothing open covers it.

## Related Docs
- docs/mechanics/02_combat_laws.md (A Kill Is Final Within The Tick), docs/guidelines/intentional_divergences.md 2.230
- .claude/handover/drafts/rpg-designer-kill-final-within-tick-ruling.md (sha 18ce869c)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN/
- /mnt/data2/rpg-measure/perc02b_merge2/probe_xp*.py, probe_c.py (lane A, executed)

## Durable state, lifecycle and clocks
No new state and no clock. A killed body's queued task is emptied on the tick it dies; the body leaves the world by the existing death and corpse path.

## Problem
The actions pass (`src/engine/pipeline_phases/actions.py:257` on main 9678a43e7) looks at the state from the start of the tick, so a body killed earlier in the pass still got its turn, was refused, and was counted as a rejection. Interaction enforcement and paid information had the same gap: a body killed that tick could complete a harvest and be given a lead.

## Approach
- A body dead by what the tick has already resolved is skipped before the legality check. Its queued task is emptied and nothing is counted.
- Interaction enforcement ends such a body's interaction without a count, and paid information skips it.
- The movement phase's check for this moved unchanged to `src/engine/killed_this_tick.py`, and the three phases that need it share it.
- Two helpers in the actions pass and one in interaction enforcement replace repeated code, so both functions stay under their length and complexity ceilings.

## Revert Path
Revert the PR. Nothing is stored, so no data needs a repair.

## Implementation Notes
- No skipped counter: nothing would read it.
- An empty task on a dead body is not read as idle: the scheduler drops an inactive body before it looks at the task.
- Not done here, by the once-per-milestone rule: divergences 2.230 and 2.231 and the parity rows that name `_killed_this_tick` / `_applied_this_tick` in the movement phase still describe the old state.
- The town heal still reaches a body killed that tick. It is added to `TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT`.

## Test Summary
Kernel scenario (default flags, seed 42, one tick, human and wolf victim, shared runner): the killed body takes no turn and the kill stands. Refused actions 2 -> 1; the one left is a living attacker whose target died first. In the control only the victim's health differs: it survives and takes its turn.

A body killed this tick takes nothing from a node, a ground item, a corpse or a chest (unit, each with a control that survives by 1 HP and takes it). The line about this in the engine's known limitations is removed.

The canonical digest test, which timed out on the loaded host, passed in the CI job "Unit · core / world".

The mechanism check's count of source files is now a minimum of 440 (owner, #1093 8036690460); the count of files no mechanism cites stays exact, and the new shared module is cited under `combat_resolution`.

Rejection counts in whole worlds, before and after (seed 42; measured before the two helper extractions, which keep the behaviour):

| world | ticks | change |
|---|---|---|
| lifecycle_full_coverage_world, dungeon_crawl (characterization fixture) | 200 | none |
| frontier_living_world | 200 | none |
| frontier_living_world | 1000 | `TARGET_INVALID` 1 -> 0; every other count and the 34 living bodies equal |
| crowded_frontier | 600 | none |

Unit: a killed body completes no harvest and gets no lead; a body that survives the same hit by one point does both. Each new killed-body test fails on the code before.

Two expectations changed in `test_same_tick_kill_survives_victim_action.py`, approved by rpg-planner-ubuntu and rpg-planner: the dead orc's queued attack is `TARGET_INVALID` -> an empty task, and its rejection count is at least 1 -> 0.

Wide run (engine, scenarios, movement, resource, core, combat, kernel, cognition, tactical, actions, architecture, integrity, kernel and adventure integration): 5002 passed, 1 failed. The failure was the tuning-literal check: the damage threshold 10 had moved unchanged into `_interrupted`. Its allowlist row now carries `renamed_from`, and the check passes. The run used the scenario file from before its move to the shared runner's scene check.

After merging main (dcbe3f378, with the shared runner): the scenario, the edited test files, the runner check and the tuning-literal check: 80 passed. A second wide run on the merged code was stopped at 25% for another session's quiet window: 974 passed, 1 failed on its time limit under host load (`test_canonical_digest_equals_reference.py`, the audit-mode run on frontier_living_world); not rerun alone, CI decides it.

## Files Changed
- tests/architecture/tuning_literal_allowlist.yaml (one row renamed)
- registries/mechanisms.yaml, docs/engine/known_limitations.md, tests/unit/tools/test_mechanism_registry_completeness_check.py
- src/engine/killed_this_tick.py (new), src/engine/interaction.py, src/engine/pipeline_phases/actions.py, movement.py, paid_information.py
- docs/mechanics/02_combat_laws.md, docs/engine/authoritative_pipeline.md
- tests/mechanic_scenarios/test_a_body_killed_earlier_in_the_pass_takes_no_turn.py (new), tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py, tests/unit/engine/test_a_body_killed_this_tick_finishes_no_work.py (new), tests/unit/cognition/test_information_seeking.py, tests/unit/movement/test_body_killed_this_tick_does_not_move.py

## Completion Summary
A body killed earlier in a tick takes no turn, completes no harvest and gets no lead, and its queued action no longer counts as a rejection. The kill, its credit and a living body's refusals are as before.
