---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
artifact_type: test_plan
tags: []
---

# Test Plan — TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT

Nothing here was run. Every run needs a host slot.

## Regression Surface

Unit:
- `tests/unit/tactical/` (surv07 precedence grid, flight free swing, low-hp retreat gate, held panic, starving hit left behind)
- `tests/unit/strategic/` (retreat ends with its threat, goal hysteresis, detour, lock release)
- `tests/unit/engine/test_lodging*.py`, `test_a_hit_wakes_a_sleeper.py`, `test_hunger_wakes_a_sleeper.py`, `test_notice_unengaged_hostile.py`, `test_move_completes_on_arriving_in_its_area.py`, `test_engaged_adjacent_hostile_takes_no_stored_step.py`, `test_safety_retreat_needs_present_threat.py`
- `tests/unit/combat/` (panic and present-threat tests), `tests/unit/movement/`, `tests/unit/ai/`, `tests/architecture/`

Integration:
- `tests/integration/observability/` (both starving tests; blow wakes sleeper; dead body not a threat)

Arena / scenarios (include `@slow`, #1093 7709730784):
- `tests/mechanic_scenarios/`

## New Tests Required

Kind pairs chosen by properties, 2 pairs x 3 seeds, each with a failing control. Suggested file: `tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py`.

| Test | Category | Verifies |
|---|---|---|
| wary predator gives no flight (A1) | scenario | no flight reason for 50 ticks outside range; distance at or beyond wariness (mode reading: open) |
| approach then flee (A2) | scenario | flight within one brain cadence; distance not shrinking unless blocked |
| no flight/non-flight/flight cycle (A3) | scenario | includes a flight-leg end with the body carrying items; control: `holds_move` removed, and pre-fix tree |
| resolved objective twin (A4) | scenario | same mode sequence as a twin with no objective, with and without items |
| lodger leaving unrested still rests (A4 guard) | unit | no freeze after the status check |
| danger over need, predation pair (A5) | scenario | hunger 85+ flees as in A2 |
| hit sleeper flees (A6) | scenario | awake and fleeing within one decision; never 3 hits asleep |
| the two existing strict xfails (A7) | integration | remove `xfail` when they pass for the stated reason; check the reason before removing |

A lodged prey cannot be hit (COMB-350); A6's lodged half is covered by that law, not a new scene.

## Proof Plan

### AC1 (A1-A7 in all 6 cases, each fails on control)
- **level**: mechanic scenario and integration (`docs/testing/test_taxonomy.md` §10)
- **proof kind**: invariant with differential control
- **oracle source**: Bible ch04 §1 and AGENCY-07 amendment; parity STRAT-295, STRAT-297. A7 versus LAW P for a still hostile: oracle: unresolved. A1 mode-versus-reason: oracle: unresolved.
- **expected effect**: the table above
- **selected commands**: `pytest tests/mechanic_scenarios tests/integration/observability/test_starving_*.py`
- **negative cases**: a sated or out-of-range predator draws no flight

### AC2 (R7 passes where it failed; R6 within 2x BASE)
- **level**: measurement kit, its own slot
- **proof kind**: differential
- **oracle source**: the designer read notes; no parity entry: oracle: unresolved
- **expected effect**: as worded in the ticket, on newly chosen current baselines
- **selected commands**: the motive kit (not a pytest command)
- **non-functional risk**: the 2026-11-22 seeds are no longer comparable

### AC3 (docs, divergence, parity, hash disclosure)
- **level**: static
- **proof kind**: architecture guard
- **oracle source**: Authoritative Mechanics Rule; new parity entry
- **expected effect**: docs name the tests that support each evidence line
- **selected commands**: `python3 tools/gate_checks/docs_search.py --changed-file <paths>`

### AC4 (changed existing expectations are an owner ask)
- **level**: review
- **proof kind**: regression
- **oracle source**: the ticket; STRAT-296 and the lodging Q-B test
- **expected effect**: `test_lodging_no_bed_and_arrival.py` stays unchanged
- **selected commands**: `pytest tests/unit/engine -k lodging`

## Scoped Pytest Commands

```
pytest tests/unit/tactical tests/unit/strategic tests/unit/engine tests/unit/combat tests/unit/movement tests/unit/ai
pytest tests/integration/observability
pytest tests/mechanic_scenarios
pytest tests/architecture
```

Never `pytest tests/`.

## Anti-Drift Test Guards

- `test_surv07_precedence_grid.py` (LAW P unchanged).
- `test_flight_weighs_free_swing*.py` (guard signature and behaviour, Step B's seam).
- `test_retreat_ends_with_its_threat.py`.
- `test_lodging_no_bed_and_arrival.py` (ACTIVE + RESOLVED while lodged).
- `test_reflex_trace_sites.py` (any new emission is traced).
