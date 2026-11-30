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

## Step 2: the fix, as RULED by the designer (drafts/rpg-designer-held-retreat-no-destination-rulings.md, ab05828b), which amends R3(a) BEFORE any read
Nothing is coded until the read is in and you have seen it.
- (a), the rule: the SAFETY_PRESSURE_RETREAT branch is NOT taken when `retreat_dest` is None or equals the subject's own tile AND at least one hostile in `hostiles` has `attacked_me_recently(h, entity, state.tick)` (`hostiles` is `classify_neighbours`' hostile list, the one the branch already uses). It falls through in the existing order: avoid, rest or eat in place, the need path, target selection. Otherwise today's hold stands (a cornered cautious subject whose threat has not struck keeps the hold: a closer that never struck does not start a fight). Not a wider fight rule: no change to who counts as hostile, to target order or to the PANIC branch (its own freeze under hits is out of scope: a limits line).
- Divergence class: Intentional Gameplay Change (a cornered cautious subject that has been struck fights back), not Bug Fix. The entry cites 2.114 ("a flight with no destination is not flight") and says why this differs: 2.114 falls through only when no tactical hostile freezes the panic; here the fall-through needs a hostile that struck.
- (b): no law yet. I report the read and the designer rules; a wake for a held flight is decision-32 territory (owner-confirm). If the read shows bodies held and hit only by closers that never struck, (a) does not apply and it comes back to the designer.
- (c): a FINDING to the designer, no change.
- One code change expected: tactical.py, the safety branch (one extra condition around the existing `if safety_retreat_warranted(...)` body). No tuning value.

## Tests (for what the read finds; unrun until the slot)
1. Unit, (a): a cautious subject with a present threat and every retreat candidate refused or none (cornered): the safety branch is NOT taken (no SAFETY_PRESSURE_RETREAT task, no own-tile target), and the decision is what the next branch gives. Control: the same subject with a clear destination still flees. Pair with the panic branch's existing test as the model.
2. Unit: the own-tile destination (the away point clamps onto the own tile) is treated as no destination.
3. A living-body control: a body with a destination keeps the move.
4. Kernel (if the read shows (a) on the scenario): the read's own scenario at the tick shows the subject no longer stands under a held own-tile flight.
Gates after the fix: tests/mechanic_scenarios, the touched domains (tests/unit/engine tactical, flight and destination tests), tests/architecture and the checkpoint/digest tests by name. Kernel pins: any moved output is reported with its cause; a repin is an owner ask.

## Docs
A divergence entry (Bug Fix, "a flight with no destination is not flight" extended to the safety branch), a parity row (strategic_cognition or combat_movement, chosen at write time), and the tactical contract section 4 line. The limits lines name (b) and (c) as open if the read finds them.

## Open questions
- None open: Q1 ruled by the designer (above); Q2 ruled by rpg-planner (this ticket takes (a); (b) and (c) go back as findings).
