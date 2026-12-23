---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
artifact_type: investigation
tags: []
---

# Investigation — TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT

Read-only, at a166462ad (src/ and tests/ equal origin/main). Nothing was run. Every finding is "inspected", not executed. Line numbers are approximate where a long function is cited by site.

## Current Behavior

### Status table

| Item | Status | Main evidence | Changed by | Existing test |
|---|---|---|---|---|
| 1a RESOLVED advances or completes in the same pass | Partly | see below | #823, #826, #995 | `tests/unit/engine/test_lodging_no_bed_and_arrival.py` (pins ACTIVE + RESOLVED) |
| 1b decided flight holds while threat holds | Partly | see below | #446, #1024, #1035, #1151 | `test_conflict04_movement_layer.py`, `test_flight_weighs_free_swing_through_kernel.py` |
| A1 wary, no panic | Done by flight reason; cannot tell the distance clause without running | `appraisal.py:104-108`, `tactical_avoid.py` `avoid_what_can_eat_me` | #1024, #1035 | `test_plant_eater_graze_and_avoid.py` (avoid + control), no 50-tick twin |
| A2 approach, then flee | Partly; cannot tell without running | `appraisal.py:105`, `tactical.py` FLEE_THREAT site | #1024, #1035 | `test_plant_eater_graze_and_avoid.py` (adjacent only) |
| A3 flight holds | Partly | see below | #446, #826, #1151 | none for "zero cycles" |
| A4 resolved goal never blocks | Not done | `tactical_objective.py:137-157` | none | none |
| A5 danger over need | Done for predator/prey pairs by reading; cannot tell without running | `tactical.py` order: flee branches precede `need_first` | #781/#995, #1016 | `test_surv07_precedence_grid.py` (faction hostiles), none for predation pairs |
| A6 wakes when hit | Wake done; "in flight within 1 decision" cannot tell | `interruption.py` `_hit_strength`; `scheduler.py` `_is_need_woken` | interruption data (#1093 7652092887) | `test_a_hit_wakes_a_sleeper.py`, `test_a_blow_wakes_a_sleeper_through_the_real_kernel.py` |
| A7 need path yields to a present threat | Not done | two strict xfails; `tactical_objective.py` `_walk_to` reads no threat | none | the two xfails |

### 1a. RESOLVED objectives
Writers of RESOLVED:
- `building_arrival.py:30-35`, `guild_join.py:77`, `guild_visit.py:80-84`, `blocker_lifecycle.py:311`, `intelligence.py:~435` (blockers), `_resolve_active_objective` (detour) and `entity_target_objective.py`: the project completes (or is closed by its outcome) in the same update. Done.
- `work_shift.py:93-94`: the old objective resolves and a new ACTIVE one is added. Done (advance).
- `lodging.py` `resolve_arrival` (~l.134-140): the objective resolves and the project stays ACTIVE by design (lodging Q-B), completing through its debt test (`intelligence.py:~1183`, and `pipeline_phases/actions.py:115-125` when a sleep ends rested). This is the fatigue / inn case of the ticket. Not done as Scope 1a words it.
- `quests.quest_to_project` creates later objectives UNRESOLVED and promises to advance them. I found no writer that advances them. This is a gap outside this ticket's trace; confirm separately.

Effects of an ACTIVE project with a RESOLVED objective:
- `tactical_objective.pursue_objective` (l.137-157) never reads `obj.status`, so with no hostile in view the subject still walks to the resolved target (`_reach_location_step`). This is the remaining literal "pull". With a need pressing and a non-acting hostile in sight, the `need_first` path does the same.
- `work_queue.py:86-90` puts it in tier 3 on every pass.
- The strategic target writers skip it (`intelligence.py:~545`, `status == ACTIVE`). The slow path then falls through to the town walk (`intelligence.py:~561-569`, mode REGROUP, when the body carries items). The fast path (`~281-299`) does not check the status and stays quiet.

### 1b and A3. Flight holding
Already true:
- A held flight keeps stepping beside an engaged hostile (`candidate_selector.py:60`, `215-218`).
- A held `ENTITY_MOVE` runs no brain until it ends or is woken (`executor.py:81-112`, `scheduler.py:76-108`).
- The town walk no longer overwrites a held move (`holds_move`, `src/core/movement_modes.py:25`; `intelligence.py:299` and `:566`), added by #1151 (`16ec20007`, 2026-12-17). Before it neither town writer had any held-move guard. This matches the traced 44 RETREAT->REGROUP switches and is very likely the main cause of the reported flip. Cannot tell without a re-trace.
- COMBAT_RETREAT projects have a typed completion with a clear window (#826, STRAT-295).

Still open, by reading:
1. A flight move ends on arriving within a tile of its clamped point (`candidate_selector.py:231-232`), threat or not. The body then holds an empty `ENTITY_ACT` and waits for its brain cadence (10 ticks, 20 under PROD_SMALL) unless a wake applies. On the completion tick and on slow-path ticks `holds_move` is false, so the town walk can write REGROUP (`intelligence.py:~561-569`). That is flight -> REGROUP -> flight again, when the body carries items and has no ACTIVE point objective. The adjacency wake (every 2 ticks) narrows it only when the hostile is adjacent and unengaged.
2. No typed "the threat that started this flight" exists. Each re-decision derives it again. THREATENING needs `coming_for`: closed within `closing_recent_ticks` (10) or hit within 10 ticks, inside range 4. A pursuer that is in reach but still drops to WARY, which yields KEEP_DISTANCE (not in `FLIGHT_REASONS`), or nothing when no retreat tile exists. The amendment says "still in reach or still closing".
3. A pressing need wakes a held flight (`scheduler.py:97-101`). For faction hostiles that are not acting, `need_first` then takes the need path (LAW P, STRAT-297). That is designed, but it differs from the amendment's "in reach" wording.

### A1, A2
- A1: no flight reason fires without THREATENING (range 4) or a faction threat term. But `KEEP_DISTANCE` uses `MovementMode.RETREAT` (`tactical_avoid.py` `_retreat`) for a WARY creature within 5. A test that reads "no RETREAT" by movement mode fails at distance 5; one that reads flight reasons passes.
- A2: "within 1 decision" holds only as "within one cadence". A predator at 2-4 tiles does not wake a held non-flight move (only adjacency, a pressing need and pursuit wake it). "Distance never shrinks" cannot be told without running.

### A5, A6
- A5: a prey has its predator in `threatening`, not `hostiles`, so `need_first` is false and FLEE_THREAT precedes the need path. A faction-hostile closing pair goes through `need_yields` (acting) and then the panic/safety terms or the fight, not necessarily flight.
- A6: a hit that took health interrupts a sleep on the next tick. A lodged body is not perceivable or targetable (COMB-350). Whether the woken prey then flees depends on the A2 terms.

### A7
Unchanged. Neither `_walk_to` nor movement weighs a hostile next to the route. Both xfails are still `strict=True` and unmarked slow, so CI (`test.yml`, `not slow and not extra_slow`) would fail if they passed; I did not check a CI run. A strict xfail also stays green if the test fails for another reason, and #1087 (known-place food choice) may have moved the merchant's route. The tick numbers in the xfail reason cannot be trusted without running.

## Mechanics / Engine Constraints

- `docs/mechanics/04_strategic_cognition.md` §1 (l.25): a resolved objective carries no pull; it states this does not yet hold.
- Ch04 "Standing Needs Escalate" and LAW P: a pressing need yields only to an ACTING hostile. A7 as worded ("a present threat to it") is wider: a still adjacent predator is an AGENCY-07 term but not an act. The merchant xfail's predator is still.
- AGENCY-07 amendment "flight holds once decided" (NOT YET SUPPORTED); engineering owns reach, safety and hysteresis.
- Ch02 §7 / CONFLICT-04: leaving an engagement is a decision; stored targets take no step beside an engaged hostile.
- `docs/engine/kernel.md` Sticky-Task Law; `docs/engine/contracts/tactical_contract.md` (objective position resolution).
- Owner rules: actions weighed from needs and goals with no per-case conditions (#1093 7651336050); no kind logic; tuning in data (#715 6997644382); a reflex lives inside the decision component (#1045 7572551320). The town walk writers in the strategic pass sit outside that component.

## Docs Requiring Update

- `docs/mechanics/04_strategic_cognition.md`: §1 limits sentence (l.25) must be corrected to what is true after the change.
- `docs/world_rules/knowledge-agency/agency-decision.md`: the amendment's evidence line, only as far as tests support it.
- `docs/guidelines/intentional_divergences.md`: Bug Fix entry for any behaviour change.
- `docs/parity_ledger/strategic_cognition.yaml`: STRAT-295/297 neighbourhood; new entry for the hold or route rule.

`docs/engine/contracts/tactical_contract.md` (path: `docs/engine/contracts/tactical_contract.md`) needs an edit only if the objective step or the flight lifecycle changes; decide at plan time.

### Candidate docs (triage)

`docs_search.py` on `intelligence.py`, `tactical.py`, `tactical_objective.py` (planned files, not a diff). Its "required" class, not confirmed as changing:

| path | hit kinds | first hit line |
|---|---|---|
| docs/engine/authoritative_pipeline.md | path | 110 |
| docs/engine/candidate_selection.md | symbol | 32 |
| docs/engine/capability_registry.yaml | symbol | 190 |
| docs/engine/contracts/tactical_contract.md | path, symbol | 15 |
| docs/engine/kernel.md | symbol | 43 |
| docs/engine/known_limitations.md | path, symbol, importer | 27 |

The rest of the MARKER output was not reviewed (output read truncated). Rerun on the real diff. Excluded docs and comment hits: not reviewed for the same reason. One stale comment to update if touched: `intelligence.py:~297` says the objective's status is not checked.

## Parity Ledger Overlap

All "verified", all P1 (no P0 found among these): STRAT-236, STRAT-280, STRAT-287, STRAT-295, STRAT-296, STRAT-297, STRAT-299, STRAT-359, STRAT-362, COMB-335, COMB-345, COMB-350, COMB-351, COMB-354, COMB-369, COMB-370, COMB-371.

Broken `test_path` values seen (not this ticket's to fix): STRAT-280 cites `tests/unit/ai/test_need_pull.py` (the file is `tests/unit/engine/test_need_pull.py`); COMB-351 parses as `tests/unit/tactical/testflight_weighs_free_swing.py` (the file is `test_flight_weighs_free_swing.py`).

## Prior Work

- `TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED` (#1151): `holds_move` guard, `end_overwritten_move`.
- `TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT` (#826).
- `TCK-20261031-A-SLEEPER-HOLDS-A-DOOR-OR-SERVICE-TILE` (#823): the source of ACTIVE + RESOLVED.
- `TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP` (#1035) and PERC-02b (#1024): shortened what "coming for me" means.
- #995: created the A7 xfails.
- Designer invariants: `/mnt/data/Working/rpg-based-simulation/.claude/handover/drafts/rpg-planner-goblin-fix-invariants.md`.

## Collision with Step B (weighing at `flight_weighs_free_swing`)

Step A needs no edit to `tactical_flight_guard.py` in any option below. If it does edit it, these collide:
- `flight_weighs_free_swing` / `_weigh_free_swing`: Step B replaces the single felt-lethal test with a flee-versus-fight weighing. A hold or "still threatened" condition added here lands on the same lines and in the same `(update, attacker_id)` return.
- The signature `(state, entity, update, site, gate)` is pinned by the double in `test_flight_weighs_free_swing_through_kernel.py:33`; the function writes exactly one reflex record per call, and Step B adds terms to that record.
- `_flight_reason` and `MovementCandidateSelector.FLIGHT_REASONS` decide what counts as a flight. Adding a reason for a hold (for example KEEP_DISTANCE) changes which updates Step B weighs.
- Step B also routes the own-tile holds through the function (`tactical_avoid._retreat_hold`, the panic hold, the LOW_HP no-route hold in `tactical.py`). `_flight_reason` returns None for those today. A Step A change to flight emission or holds in `tactical.py` / `tactical_avoid.py` collides there.
- Step B's "hits taken in flight" needs a definition of "fleeing" (RETREAT mode is not it: kiting and KEEP_DISTANCE use it). Any Step A flight-hold record should be that definition, designed once.

## Risks and Open Questions

1. **The headline defect may already be fixed.** A re-trace on current main should come before any code (the Step B ticket allows exactly this).
2. **1a against lodging Q-B (owner or designer).** Completing the fatigue project at lodging would contradict divergence 2.155 and existing test expectations (an owner ask). The narrow reading "a RESOLVED objective gives no direction" meets ch04 without completing.
3. **Freeze risk.** A status check in `pursue_objective` alone can strand a body that leaves its bed early: the live fatigue project is "continued" at the same target and nothing re-activates the objective. Re-activation at the leave step, or re-pointing, must be designed with it.
4. **A7 against LAW P (designer).** Which wins for a still adjacent hostile? A7 should be a cost in the route or destination weighing, not an `if` (owner rule).
5. **A3 "in reach" (designer).** Is KEEP_DISTANCE a continuation of a flight, or a non-flight that breaks A3?
6. **A1 by mode or by reason (designer).**
7. **Route cost is shared** with `TCK-20261122-A-FLEEING...` rules, Step B and town-behaviour tickets (`TCK-20261209-TOWN-RETURN-...`); a town-walk change overlaps the latter.
8. Trace worlds and seeds from 2026-11-22 are not comparable after #1087, #1123, #1172 and others.
9. AC2 (R7, R6) is measured, not testable by reading.

## Anti-Drift Hazards

- Do not reopen LAW P (STRAT-297) as a side effect of A3 or A7.
- Do not change `present_threat_terms`: it is shared by panic, retreat adoption/completion and shift wake.
- Do not add a kind check or a per-case `if`; no constant in `src/` for reach or hysteresis.
- `intelligence.py` (1569 lines) and `tactical.py` (886) are under the code-health ratchet; put new logic in a small module.
- `redirection.py` also writes the town walk with no held-move guard; I found no caller. Do not "fix" it here.

## Smallest remaining change set

0. **Re-trace first** (no code): the goblin-30 shape on current main. It decides whether 1b/A3 needs anything.
1. **A4 / 1a (small):** one "objective owns direction" test (`status == ACTIVE`) read by `pursue_objective` and by the fast path, plus re-activation of the fatigue objective when a lodger leaves unrested. No new durable record.
2. **A3 (conditional on step 0):** close the gap between flight-leg end and the next decision while the threat still holds (a wake, or re-aim inside the decision component), so the town walk cannot fill it. A typed flight record only if the re-trace shows the recency-based predicate drops live pursuers.
3. **A7 (the real remaining behaviour change):** a threat cost in the need step's destination/route weighing. Largest and design-bearing (design-fit review trigger); a candidate to split into its own ticket.
4. Tests for A1-A6 as scenarios, mostly characterisation.

**Is a behaviour change needed at all?** Yes, but probably not for the headline flip. A7 is certainly still needed (strict xfails, no code reads threat on a route), and A4 is visibly unmet in code. The RETREAT/REGROUP loop itself may need nothing further after #1151; only a run can say.

## Probe readings, 2026-12-23 (head f8a8f1820; q330 `probe_v2.py`, q331 `probe_a1.py`; no src or test edit after)

Labels: **measured** = in the probe output; **read** = from source, not run; **inferred** and **not verified** as said.

### A4, the 10 red goblin cases: two causes

**(A) 7 cases** (gap40 carried=0, seeds 42/43/49, first difference tick 20; gap6 carried=0, seeds 42/49, tick 23; gap6 carried=1, seed 42 tick 20 and seed 43 tick 19).
- Measured: the held arm's finished p1 is marked COMPLETED by the strategic pass labelled tick 19, which adopts nothing; the twin adopts a project in that pass (STABILIZE, or HARVESTING for seed 43 gap6). The writer that differs is `intelligence.py:559` (twin only). The held prey then stands, or regroups (seed 43: `tactical.py:383`).
- Inferred: in the gap6 cases p1 completed before the probe window; the difference shows once the flight move ends.
- Read: the completing line is `intelligence.py:1183-1190` (`evaluate_strategic_intent`: a fatigue project completes when the body is rested), reached from the fused pass at `intelligence.py:505` under the cadence test at `:488`. It `return`s, so the adoption code further down is not reached in that call and the pass makes no second call. The completion block at `intelligence.py:415-437` does not fire here: it needs an ACTIVE objective.
- Inferred: PROD_SMALL `strategic_intelligence=20` (`config/profiles.py:129`), so seed 42's prey (id 22) is due at `state.tick` 18 and next at 38.
- Not a pull toward the finished target (measured: the held arm steps toward it no more often than the twin, equal once).

**(B) 3 cases** (gap40 carried=1, seeds 42/43/49, first difference tick 1).
- Measured: only the held prey is given the town walk, `intelligence.py:301` -> `regroup_to_town_update` (`destination_suppression.py:177`).
- Read: **the twin is NOT a `StrategicWorkQueue` candidate on tick 1** (checked for seed 42, prey id 22). The held prey is urgent tier 3 because its current project's objective is RESOLVED (`work_queue.py:88-89`). The twin has no project, so it waits for the background sweep (`work_queue.py:118`): PROD_SMALL resolves to `LOW_MEMORY` (`optimization_profiles.py:272`, `:202`), sweep interval 5, and `(0 + 22) % 5 != 0`.
- Inferred: the twin's first sweep is `state.tick` 3 (tick 4), which matches q305's first difference at tick 4 for these cases at base. So the change did not add a town walk the twin would not get; it moved it from the sweep to tick 1. Not verified: the twin's row at tick 4 (outside the probe window).

### A1, goblin seed 43
- Measured: project `stabilize_goblin_camp` adopted at tick 19 (`intelligence.py:559`), target (110, 37.5), past the wolf. WANDER, objective ACTIVE, no task reason. Distance 6 (t19), 5 (t20), 4 (t22), 3 (t23), 2 (t25). No reaction until the decision at tick 29, then KEEP_DISTANCE (`tactical_avoid.py:82`), movement mode RETREAT.
- Read: KEEP_DISTANCE is not a flight (`avoid_what_can_eat_me` docstring).
- So a change to the RETREAT predicate alone would not pass A1: its second assertion (distance >= 5) fails too.
