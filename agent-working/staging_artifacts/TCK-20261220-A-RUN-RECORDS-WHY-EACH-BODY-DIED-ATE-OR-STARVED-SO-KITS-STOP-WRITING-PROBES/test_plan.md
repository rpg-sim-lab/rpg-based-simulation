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
- **Refusals:** an EAT refused by taboo, one out of reach and one on an empty corpse get three different derived reasons; an emitted row keeps its typed reason; a refused bed, a repair and an ore harvest give no meal refusal; a movement code in the same tick does not hide the EAT failure; an EAT with no corpse objective gives a null target and is counted. Loot: full and partial refusals; a node or ground item on the corpse's tile gives none; two corpses on one tile follow the router's order; a passer-by gets `arrived: false`; at most two rows per body and corpse; a body with no taboo gives none.
- **One failed EAT, one row:** emitted and derived for the same body and tick give one `derived` row with `emitted_reason`, and the counts see one. The corpse comes from the prior `task.payload` when that and the objective differ, and from the objective when the payload has none.
- **Who is asked:** a body outside `get_relevant_entity_ids(..., "interactions")` standing on a refused corpse gives no loot row.
- **Loot:** one row per accepted CORPSE transfer, with the food taken; a rejected transfer and a coin-only one list no food.
- **Lines:** every row has `need: "hunger"`, and a changed constant in `need_lines` moves the crossing (no number in the module); up and down for each of the three lines, exactly at the line, and a body first seen above a line.
- **Food known:** a source the body cannot perceive is absent (AC4); a known source beyond the reach is listed but is not `nearest_in_reach`; a refused carcass is under `refused_carcasses` only.
- **Food true:** a source the body does not know appears in `food_true` and not in `food_known`; the row is labelled TRUE.
- **Attacks:** the rows tally to the same numbers as `RunLedger._attacks` for one update.
- **File:** header and footer present; a full queue raises `dropped`; a failing write raises `write_failures`; a worker that outlives its join leaves counts the reader refuses; a taken file name gets the next suffix; an exception inside `observe` leaves the tick unharmed and raises `errors`; two runs of one seed give equal rows after the header.
- **Settings:** missing, invalid, zero and negative values raise when the record is requested, and are not read when it is off.

## Unit: `tests/unit/ai/` and the moved rules

- `food_observation`: each function, and that the entity and state compare equal before and after.
- **Agreement with the router (C3):** `loot_refusal` against `InteractionPhase._target_at` on four fixtures: a node wins; a ground item wins; a mapped corpse is refused whole; another corpse on the tile is taken.
- **Person pin:** for every species in the catalogue, `is_person` equals the `people` fact `any_people` reads.
- **`governor_transition_event`:** the same event as before the move on a transition, None without one.
- The existing `RunLedger` tests pass with no change to their expected values.

## Architecture: `tests/architecture/`

- `cause_record.py`, `tick_facts.py` and `food_observation.py` contain no state write (`object.__setattr__`, assignment to an entity or state attribute) and import nothing that applies updates.
- `observe` reaches no file I/O call.
- **C4:** no module under `src.ai`, `src.engine` or `src.systems` imports `food_observation`.
- `cause_record.py` passes only the prior state to `food_observation` (a spy on the live state sees no spatial cache attribute added by the observer).
- Existing guards that must pass: `test_phase18_import_boundaries.py`, `test_phase19_*`, import-linter, the code-health ceilings.

## Integration: `tests/integration/observability/`

- **Kernel twin, small world, about 200 ticks:** record on and off give equal state hashes at every tick. Run once with mode OFF and once with LIGHT.
- **OFF writes a record:** with the switch set the file exists and has a footer; with it unset there is no file and no extra thread. After shutdown the record's thread is gone, and a raise at opening leaves none.
- **Real eat failure:** a body whose hunger objective names a refused corpse gives the `food_taboo` row with that corpse, through the real pipeline. This proves the rejection event and the objective both reach the observer, although the task payload does not.
- **Two kernels in one process** write two complete files.

## Reader: `tests/tools/`

- Each command on a small hand-made file, with and without the `taboo` field; a missing footer, `dropped`, `errors`, `write_failures` or a row-count mismatch is refused; `need-harm` matches a hand count, including a body still above the line at the end and one that died there.

## Host runs (through the lead)

| id | AC | run | pass |
|---|---|---|---|
| H1 | 1 | crowded_frontier s42 and frontier_living_world s456, 1000 ticks, mode OFF, record on and off | state hash equal every 100 ticks and at the end, and at least one starving crossing per world (else the perception reads were not exercised and the run is extended) |
| H2 | 2 | the three gate worlds, head with the record on against base, mode OFF, interleaved on an idle host | median tick ratio at or under 1.03 |
| H3 | 3 | one 7200-tick gate run, record on | `unknown_deaths`, `unknown_killers` and `unsourced_meals` all 0, `dropped` and `errors` 0 |
| H4 | 5 | rpg-planner's q128 kit on the PR head, on u24 | the reader's answers equal the kit's console |

H3 can reuse an H4 cell if the record is on there. If a number in H3 is not 0, the row behind it is reported; the counter is not relaxed.
