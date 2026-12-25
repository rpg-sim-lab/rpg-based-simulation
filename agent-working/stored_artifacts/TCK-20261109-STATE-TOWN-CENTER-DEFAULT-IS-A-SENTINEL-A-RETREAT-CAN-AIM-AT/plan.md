---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT
artifact_type: plan
tags: [cognition]
---

# Plan — a world with no town has no town centre

Evidence: `investigation.md`. No code until the owner's dispatch yes and the designer's call (questions 1 to 3) are recorded in the ticket. Start from main after the region-stabilization PR merges.

## Steps

1. Ticket: correct Scope and Related Code Areas (line numbers, `RecoverScorer` out, 5 town-less worlds), record the calls, move to `inprogress/`.
2. Write the failing tests (below).
3. `state.py:1255`, `worker_protocol.py:107`: `Optional[Tuple[float, float]] = None`. `compiler.py:936`: pass `town_center` through.
4. `scorers.py`: `TownScorer` and `CombatRetreatScorer` return utility 0 with no target when it is `None`. `ResolveBlockerScorer`: utility 0 when the blocker names no place and there is no town.
5. `adventure_scorer.py`: with no town, RECOVER targets the body's own tile (as divergence 2.268 rests in place); ASK_INFORMATION returns no candidate. Never emit a candidate with a `None` target (it stalls, `adventure_scorer.py` risk comment).
6. `redirection.py:139`: skip the regroup when there is no target. `intelligence.py:302`, `:560` need no change.
7. `search_cells.py:405`, `home_storage.py:20`/`:65`, `town_navigation.py:34`: no centre means no mark, no storage access, not in town. `navigation.py:36`: no anchor, return `None`.
8. `scheduler.py:56`: keep today's behaviour (`state.town_center or (0.0, 0.0)`, commented as a level-of-detail reference, not a destination). See question 4.
9. Docs: the four required in the investigation; `graphify update .` only from a checkout with a real graph.
10. Verify: tests below, `tests/unit/{strategic,ai,engine,core,movement,world,worldbuilding,domains,tactical,worldassembly}`, `tests/mechanic_scenarios`, `tests/integration`, `tests/architecture`, mypy, code-health gate. Then a SimQ sample on the four anchored town-less worlds before readiness. All runs need a host slot.

## Tests

- **Real-kernel scenario** (`tests/mechanic_scenarios/`, default flags, pinned governor as in `tests/unit/engine/lodging_kernel.py`): town-less state, a hurt hero away from the origin with a full bag, an acting hostile adjacent; run about 30 ticks. Assert every tick: no objective `target_position` and no `navigation.target` equals `(0.0, 0.0)`, and no TOWN_RETURN or COMBAT_RETREAT project appears.
- **Control:** the same state, seed and ticks with `town_center=(20.0, 20.0)`: a COMBAT_RETREAT project aims at (20,20). This shows the scenario reaches the scorer. Also run the scenario on the old code and record that the first test is red.
- Unit: each scorer in step 4 and both adventure families, with and without a town.
- Unit: a compiled world with no town region has `town_center is None`; the existing town case is unchanged.
- Rewrite `test_row5_current_behaviour_the_default_town_center_sentinel_is_a_valid_regroup_target` and the `town_center_sentinel` differential row to `None`: no regroup on either path.
- Guard: redirection pass with a loaded body, no town tiles, no centre: no target, no exception.
- Save: an old-style state holding an explicit `(0.0, 0.0)` still scores as before (documents the limit).

## PR body points

- Problem: a town-less world sent bodies to (0,0); 5 committed worlds are town-less, one with a `settlement` region.
- Approach: typed absence; town-directed goals and fallbacks stand down; tactical flight unchanged (divergence 2.66).
- Behaviour change: those 5 worlds only; list what was measured and the slow tests run.
- Save compatibility: old town-less checkpoints keep `(0.0, 0.0)`; the canonical hash changes for town-less states only.
- Revert path: revert the commit; no data migration.

## Open questions for rpg-planner

1. Confirm a town-less world is valid (5 committed worlds say yes), so assembly does not refuse it.
2. Retreat with no town: score zero (recommended), or give the goal the `retreat_destination` point of divergence 2.66?
3. Should a `settlement` region count as a town for `highland_traverse`? Recommended: no, not here; file it as a content question.
4. LOD measured from the origin in town-less worlds: leave it (recommended, file a follow-up) or full frequency, which raises tick cost?
5. Old checkpoints: accept the limit (recommended), or convert `(0.0, 0.0)` with empty `town_tiles` to `None` on restore?
6. Owner yes for dispatch is still required by the ticket; has it been given?

## rpg-planner's approval (2026-12-25, plan f3276a83a APPROVED with these changes)

Code starts after the region goal removal is pushed. rpg-designer's answer on question 2 comes before code.

1. A world with no town is valid.
2. The retreat goal scores zero; the flight keeps the point of divergence 2.66 (subject to rpg-designer).
3. A settlement is not a town. #1341 corrects `highland_traverse`: do not touch it; merge main before counting town-less worlds (four then remain).
4. Leave the origin-based level of detail, with a comment, and file a P3 ticket.
5. Old checkpoints keep (0,0): accept, and say so in the PR body.
6. No separate owner yes (#1093 8024823309); write that into the ticket in place of the old line.

Changes:
- Step 10: no SimQ sample and no full-world run before merge (#1093 8024911069): CI, mypy, code health, import contracts, the scenario.
- Scenario: two kinds differing in the property that matters (one has a use for a town, one has none). The hurt body gets a second case, hungry with a full bag and no threat, so the town goal is reached; the control with a town must show TOWN_RETURN and COMBAT_RETREAT.
- Assert the bodies still act: with no town goal a hungry body goes on to look for food and does not stand without a goal for the whole run. If it stands idle, stop and tell rpg-planner before adding anything.
- Step 9: Bible 06, the compiler contract and Bible 04 now; SUB-387 and the divergence entry wait for the milestone (list them in the ticket).
- Step 5, "rest in place": an ordinary target of the body's own tile; no new branch by world.

## rpg-designer's ruling (2026-12-25), part of the plan; no second read before code

#1341 lands first.

Question 2: yes to the absent centre and no town goals, with one change. "Rest here" (RECOVER with no usable inn) scores 0 while a threat is present. The tactical flight starts only on panic, high safety pressure or below 15% health, so a calm body between 15% and 50% would otherwise lose its retreat and could rest beside the foe.
- One rule for all worlds, no no-town branch. An inn stays allowed. The adventure RECOVER on the own tile follows the same rule.
- Disclose in the PR body: in town worlds a brave, tired body also stops resting beside a foe.

Tests to add:
- A calm body at about 30% health and one at 45%, each with an acting foe beside it: neither rests while the threat is there, and each does something the test names. If one stands idle, go back to rpg-planner.
- The scenario asserts that no goal target lies outside every region, not only that none is (0,0).

Also: `ResolveBlockerScorer` takes the first active blocker that has a destination, not only the first.

## Deviations

- Adventure RECOVER with no inn goes to the body's own tile in every world, not the town centre (from "no new branch by world"): a town-world change too, to be stated in the PR body.
- The highland townspeople scenario's control arm had relied on the `(0.0, 0.0)` default; it now stages that point itself.
- Existing unit tests and the lodging fixture that relied on the default now set `town_center` explicitly.
