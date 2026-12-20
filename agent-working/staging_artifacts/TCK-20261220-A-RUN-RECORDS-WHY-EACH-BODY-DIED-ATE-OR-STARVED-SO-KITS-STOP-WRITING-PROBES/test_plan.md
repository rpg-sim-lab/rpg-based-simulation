---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES
date: 2026-12-20
tags: [observability]
---

# Test plan: the cause record

Nothing is run at plan stage. Local tests stay scoped (no full suite); host runs go through the ubuntu lead, behind the R3a arms.

## Unit: `tests/unit/observability/`

- **Deaths:** one row each for COMBAT, DEFEAT, HAZARD and STARVATION; the killer is named for a non-person victim; a killer that died on the same tick still has its kind; a COMBAT death with no attacker counts in `unknown_killers`; a removed body gives a row.
- **Meals:** carried item, corpse (id, dead eid, species), corpse emptied by that meal, dead body no longer in state (species unknown, corpse id kept), inn, node; a drop with no source counts in `unsourced_meals`; a purchase with a tiny drop is no meal.
- **Refusals:** an EAT refused by taboo, one out of reach and one on an empty corpse get three different derived reasons; a rejected transfer keeps its emitted reason; a full loot refusal and a partial one each give one row and no second row while both stand; a body with no taboo gives none.
- **Lines:** up and down for each of the three lines, exactly at the line, and a body first seen above a line.
- **Food known:** a source the body cannot perceive is absent (AC4); a known source beyond the reach is listed but is not `nearest_in_reach`; a refused carcass is under `refused_carcasses` only.
- **Attacks:** the rows tally to the same numbers as `RunLedger._attacks` for one update.
- **File:** header and footer present; a full queue raises `dropped`; an exception inside `observe` leaves the tick unharmed and raises `errors`; two runs of one seed give equal rows after the header.
- **Settings:** missing, invalid, zero and negative values raise when the record is requested, and are not read when it is off.

## Unit: `tests/unit/ai/` and the moved rules

- `food_observation`: each function, and that the entity and state compare equal before and after.
- The existing `RunLedger` tests pass with no change to their expected values.

## Architecture: `tests/architecture/`

- `cause_record.py`, `tick_facts.py` and `food_observation.py` contain no state write (`object.__setattr__`, assignment to an entity or state attribute) and import nothing that applies updates.
- `observe` reaches no file I/O call.
- Existing guards that must pass: `test_phase18_import_boundaries.py`, `test_phase19_*`, import-linter, the code-health ceilings.

## Integration: `tests/integration/observability/`

- **Kernel twin, small world, about 200 ticks:** record on and off give equal state hashes at every tick. Run once with mode OFF and once with LIGHT.
- **OFF writes a record:** with the switch set the file exists and has a footer; with it unset there is no file and no extra thread.
- **Real eat failure:** a body ordered to eat at a refused corpse gives the `food_taboo` row through the real pipeline. This proves the failure reason and the task's corpse id both reach the observer.
- **Two kernels in one process** write two complete files.

## Reader: `tests/tools/`

- Each command on a small hand-made file; a missing footer, `dropped` or `errors` is refused; `need-harm` matches a hand count, including a body still above the line at the end and one that died there.

## Host runs (through the lead)

| id | AC | run | pass |
|---|---|---|---|
| H1 | 1 | crowded_frontier s42 and frontier_living_world s456, 1000 ticks, mode OFF, record on and off | state hash equal every 100 ticks and at the end |
| H2 | 2 | the three gate worlds, head with the record on against base, mode OFF, interleaved on an idle host | median tick ratio at or under 1.03 |
| H3 | 3 | one 7200-tick gate run, record on | `unknown_deaths`, `unknown_killers` and `unsourced_meals` all 0, `dropped` and `errors` 0 |
| H4 | 5 | rpg-planner's q128 kit on the PR head, on u24 | the reader's answers equal the kit's console |

H3 can reuse an H4 cell if the record is on there. If a number in H3 is not 0, the row behind it is reported; the counter is not relaxed.
