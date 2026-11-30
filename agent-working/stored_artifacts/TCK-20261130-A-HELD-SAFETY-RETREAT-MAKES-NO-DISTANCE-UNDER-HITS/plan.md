---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS
artifact_type: plan
tags: []
---

# Plan: a held safety retreat makes distance, or the read says why it does not

Written before the work (2026-11-30, at the start of the ticket). Outcome at close: the executed read ran (class (b) for both newborns; rules (a) and (c) 0 ticks), the fix is one line in `arrived_in_area`, and the owner decisions are #715 7272971741 (pinned row) and #715 7277401976 (strict xfail on the deliberate-attacks test); see the ticket's Implementation Notes and Test Summary. Lines below that say NOT RUN were true when written.

Written before implementation (2026-11-30, rpg-implementer-3). File-only: nothing run. Branch rpg-held-retreat-makes-distance off main 56b538ac6, worktree /mnt/data2/rpg-wt/held-retreat. Sources: the ticket, designer ruling R3 (drafts/rpg-designer-newborn-flee-ruling.md, 7b668cf8), the newborn diagnosis (m1close/newborn_deaths_calibration_diagnosis.md, 7522a687).

## The two shapes (pre-3b traces, executed by the designer, not re-run on this code)
- main 39: holds SAFETY_PRESSURE_RETREAT on one tile from t132, one tile from hostile 33, hp 40 to 8, no decision change seen.
- calib 39 and 40: step between two tiles with hostiles closing and hitting.

## What the code does today (INSPECTED on main 56b538ac6; each a candidate cause, none executed)
1. Rule (a) candidate. The SAFETY_PRESSURE_RETREAT branch (src/engine/tactical.py, the block that begins "Safety pressure (AGENCY-07)") computes `retreat_dest = retreat_destination(...)` and then `retreat_to = _destination_or_hold(entity, retreat_dest)`: with no destination it STORES THE SUBJECT'S OWN TILE as the target, in RETREAT mode, with an ENTITY_MOVE task and the reason SAFETY_PRESSURE_RETREAT. The PANIC branch above it already carries the ruling "a flight with no destination is not flight" (divergence 2.114): its guard takes the flight only when `panic_destination is not None` (or a real tactical hostile keeps the old freeze) and otherwise falls through. The safety branch has no such guard. `retreat_destination` returns None when the subject is outside every region, is cornered (the away point clamps onto its own tile), or every candidate is refused by `propose_target` (away, half distance, the home-region centre).
2. Rule (c) candidate. `flight_weighs_free_swing` (src/engine/tactical_flight_guard.py): a flight into a free swing the subject has felt as lethal (`felt_lethal_attacker`) and that is not an evasive flight is replaced by ATTACK, or the held swing, or "hold on the subject's own tile in RETREAT mode with no task". That is by design (CONFLICT-04), and a hold under hits from this branch is exactly its output: a FINDING for the designer, no change.
3. Rule (b) candidate. A destination exists but no distance is made: the step is refused at movement (a failure recorded), or a held ENTITY_MOVE runs no brain until it ends (decision 32), so a move that cannot complete holds its owner, or the target flips between decisions (the two-tile bounce: each brain run picks the opposite side of the threats).

## Step 1: the executed read (host slot, ask rpg-planner)
Script written, NOT RUN: /mnt/data2/rpg-measure/held_retreat/read_held_retreat.py (v2, after the designer's blockers B1 to B3; the sha is in the S9 ask). Run in a scratch archive of main (cwd = the archive root), outside any approved tree, one process at a time. It replays the controlled natural-path scenario with no state edits and records PER TICK, for each newborn from its first state to due + 80: position, hp, last_hit_tick, task and reason, navigation target and mode and purpose, the perceived hostiles with Manhattan distance, whether a threat is present, the retreat_destination parts (the region, the away and half candidates and whether `propose_target` refused each, the home candidate), the felt lethal attacker, the evasive-flight flag, what the decision returns now (reason, target, target == own tile), and the movement failure reasons of the tick (best effort, wrapped).
The read is classified by the reader afterwards, per shape, by the ruling's rules:
- (a) the stored target equals the subject's own tile while the reason is SAFETY_PRESSURE_RETREAT and retreat_destination returned None (candidates absent or refused);
- (b) a destination existed, the task held it, and the position did not move away (a failure reason or no brain run), or the target alternates between two sides;
- (c) `felt_lethal_attacker` is set, the flight is not evasive and the decision is the hold on the own tile (no task) or the held swing.
If neither shape reproduces on main after 3b (the newborn wake and perception now differ), the ticket closes as NOT REPRODUCING with the read cited.

## Step 2: the fix, as RULED on the executed read (drafts/rpg-designer-held-retreat-arrival-ruling.md, 9663f631), which WITHDRAWS the ab05828b rule (a) change
- The read (main 56b538ac6, out_1): class (b) for both newborns; (a) and (c) had 0 ticks. Cause: `candidate_selector.arrived_in_area` ends KEEP_DISTANCE, FLEE_THREAT, AVOID_HOSTILE and PANIC_RETREAT on arrival (2.113, 2.114) and SAFETY_PRESSURE_RETREAT is not listed; it is in FLIGHT_REASONS, so the engaged-hostile release skips it, and a held move runs no brain. A missing arrival end, not a failing step.
- The fix: `SAFETY_PRESSURE_RETREAT` joins the within-a-tile group of `arrived_in_area` (beside AVOID_HOSTILE and PANIC_RETREAT). Both dispatchers get it through `move_ends_here`. `ARRIVAL_ENDS_MOVE_REASONS` is not changed (the hunting branch reads it). No wake, no new field, no tuning value. Divergence class: Bug Fix (2.113's omission).
- WITHDRAWN: the ab05828b change (the safety branch falls through for a struck, cornered subject) and its six tests: 0 ticks in the read. This ticket carries no rule-(a) gameplay change; ending an arrived safety retreat is a behaviour change (owner decision #715 7272971741).
- (b)'s remaining part (a hit body held under a flight still short of its point) is not seen and not ruled; (c) a finding with 0 ticks.

- A PINNED EXPECTATION IS CHANGED by the fix, by owner decision #715 7272971741 (ask 95d796dc; designer answer b3297d47): the row `SAFETY_PRESSURE_RETREAT` in `test_a_move_without_an_area_is_not_ended_by_standing_near_its_point` was listed since e5cba62c6 (where it took PANIC_RETREAT's place) with no recorded reason; it moves to the within-a-tile group. The PR body names the row change.

## Tests: see test_plan.md

## Docs
Divergence 2.254 (Bug Fix; provisional number, renumbered at merge), 2.113 amended, the COMB-345 parity row, and the tactical contract line.

## Open questions
- None open: Q1 ruled by the designer (above); Q2 ruled by rpg-planner (this ticket takes (a); (b) and (c) go back as findings).
