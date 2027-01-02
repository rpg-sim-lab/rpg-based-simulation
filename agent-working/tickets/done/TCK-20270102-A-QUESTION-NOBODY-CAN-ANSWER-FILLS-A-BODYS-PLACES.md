---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES
phase: done
date: 2027-01-02
tags: [cognition]
---

# TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES

## Title
A body asks only someone it knows, and once at a time about one thing

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
A lead that turns out false leaves an open question (`UnknownFact`, priority 0.7). `InformationNeedDetector` (`src/engine/domain/cognition_extras.py`) starts an ACTIVE `INFORMATION_SEEKING` project for it on every decision, because the link that should prevent a second one (`seeking_project_id`) is read and never written. Only `paid_information.py` ends such a project, and no shipped world has an informant. Three of them fill all places of a body, and no goal that needs a new place starts until its need escalates.

Measured (urban_political 44, t5600 to 6230, a subagent's count): 24 of 25 living bodies hold three. With at most one each: standing without a goal near the inn 9,411 to 624 body-ticks, meals 9 to 19, collapses 6 to 0.

## Problem
A lead that failed left a question. The body started an asking project about it although it knew nobody to ask, and because such a project could not end, it started another every ten ticks until all project places were taken. It could then no longer choose to eat or sleep: it stood at an inn door, or collapsed again and again.

## Approach
- A body starts asking only when it knows a living informant itself; the payment step asks the same people.
- Every asking ends: answered, nobody left to ask, refused, or out of time. The question stays noted and is left alone for a quiet spell.
- "Already asking" is read from the body's own projects; the saved field `seeking_project_id` is gone and the state digest is `flat-sha256-v11` (an old save loads, and its stuck projects end at the next decision).
- The concurrent executor's packet now carries the information providers, so a worker answers as the sequential executor does.

## Durable state, lifecycle and clocks
One saved field removed (`seeking_project_id`); no new one.

## Revert Path
Revert the pull request; no world data and no content file changes.

## Scope
rpg-designer's rule (2027-01-02): a body starts asking only when it knows somebody it could ask, and has one asking project at most about the same thing. Without such a person the question stays noted and takes no place.
1. "Knows somebody": an informant this body itself knows, alive and able to answer; never the registry of the whole world. The payment step asks the same people.
2. Every asking project has an end: answered, nobody left to ask, refused, or a time limit. The question stays noted and is not asked again at once.
3. "Once" is read from the body's own projects; `seeking_project_id` is removed.
4. Stuck projects of an old save end as ABANDONED.

## Out of Scope
- Informants in the shipped worlds.
- Other project kinds that can start and cannot end: named here, not repaired.
- The ring of idle bodies round a door: looked at again after this.

## Acceptance Criteria
- A body whose lead failed and that knows no informant starts no asking project, eats and sleeps as one without the question (real-kernel scene, human and goblin); the control with a known informant asks once and gets its answer.
- Asking ends in each of the four ways, and is not started again before the quiet spell is over.
- An old save with three stuck projects loads, and they end at the body's next decision.

## Related Tickets
- TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE (F17, same area; keeps `information_providers`)
- TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST (its counts are taken on top of this)
- TCK-20261223-BODIES-STANDING-ROUND-A-GUILD-DOOR

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/strategic_cognition.yaml STRAT-229

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES/

## Related Code
- src/engine/domain/cognition_extras.py, src/engine/pipeline_phases/paid_information.py, src/core/strategic.py (`expire_suspended`), src/core/self_model.py, src/engine/checkpoint_schema.py

## Implementation Notes

### Decided
- `people_to_ask` lives in `src/core/creature_cards.py`, not beside the detector: `systems` may not import `engine` (import contract). The informant must be carded, registered, alive and active; `knowledge_domains` is not read, because nothing in `src` maps it to a question.
- **Differs from plan point 3:** an answer no longer removes the project, it ends it COMPLETED / `ANSWERED`. Nothing removes the open question, so a removed record left no end tick and the body would ask and pay again at once (against criterion 2).
- New `ProjectEnd` values `ANSWERED` and `NOBODY_TO_ASK`. The time limit uses `TIME_SPENT`, a refusal `REFUSED`. Ends by clock are `expire_asking` in `src/core/strategic.py`, merged into the suspension expiry update.
- The access-audit declaration of the strategic pass is unchanged: it pins static reads of the entry function only, and the pass now reads `information_providers` through a callee.

### Changed old tests, each with its rule
- `test_information_seeking.py`, `test_information_seeking_wiring.py`: the body gets a card of an informant (rule 1); cases on `seeking_project_id` removed (rule 3); the answer ends the record (rule 2); the registry is never sorted (rule 1: own cards only).
- `test_project_end_record.py`: two new end values (rule 2).
- `test_project_end_sites.py`: `paid_information.py` now ends projects (rule 2).
- `test_creature_cards_are_read_in_one_place.py`: `people_to_ask` added to the functions that walk every card (rule 1).

### Tried and failed
- `people_to_ask` in `cognition_extras.py` broke the systems-to-engine import contract.

### Other project kinds that can start and might not end (named, not repaired)
| kind | who starts it | what ends it | can it fill a place for good |
|---|---|---|---|
| EXPLORATION (`project_investigate_scar_*`) | `EventInterpreter.interpret_scar_detection` | nothing found | not today: no caller in `src` |
| INFORMATION (adventure route) | `ADVENTURE_ROUTE` goal, ASK_INFORMATION family (weak weapon; needs a town centre, no informant) | not traced | not traced |
| other route, quest, contract, detour and goal projects | their own writers | not traced in this change | not traced |

### Found in review and repaired
- The worker packet did not carry `information_providers`, so any body with an open question stopped a run with the profile's own executor. The packet carries it now (`_carried_as_they_are`, `src/engine/executor.py`) and the scene runs with both executors.
- An answer that had grown old counted as failed, so the body asked and paid again after every quiet spell. Only an answer that proved wrong opens the question again.
- Several live projects about one thing (an old save) were answered one by one. One answer ends them all.
- A project paid for in the tick its time ran out was recorded `TIME_SPENT`. The phase no longer pays for a project whose time is up.

### Measured (urban_political, seed 44, 7,200 ticks, main against this branch)
| | main | this branch |
|---|---|---|
| bodies whose project places are all taken by asking projects | 24 of 25 | 0 |
| bodies that stood on one tile for more than 1,000 ticks awake | 20 | 1 |
| collapses | 9 | 3 |
| starved | 0 | 0 |

Before the repair, frontier_living_world 45 and crowded_frontier 45 showed no stuck project in 5,000 ticks.

### Moved pins
None. The state digest lost one key and is `flat-sha256-v11`; the pinned fixture holds no open question, so its value is the same.

### Limits
- No shipped world registers an information provider, so today every open question stays noted.
- The answer itself costs nothing yet: a payment to a creature names no payee, so the resolver debits nothing (`is_no_payee`, `src/core/conservation.py`). It was so before this change.
- When three stronger goals hold all places, a new asking project is dropped in the tick it is proposed and proposed again later. It takes no place.

### Not caused by this change
- `test_bravery_quartile_combat_rate_2x` fails on main too. No body in its world ever held an open question.

## Test Summary
- Real kernel: `tests/integration/scenarios/test_a_question_with_nobody_to_ask_takes_no_place.py` (human and goblin, both executors; the control with a known informant asks once and gets its answer).
- `tests/unit/cognition/test_asking_ends.py`: the four ends, the quiet spell, an old save with three stuck projects, one answer for duplicates.
- Wide run over the unit, integration, scenario, architecture and static tests: 13,872 passed. Two structure checks named the new packet helper and are updated; three tests that ran out of time under load pass alone; `test_bravery_quartile_combat_rate_2x` fails on main too.
- `test_the_sequential_and_the_concurrent_executor_give_the_same_world[frontier_living_world]` ran over its ten minutes on this host; the three other worlds are equal, and a tick costs the same as on main (110 s against 118 s processor time for 600 ticks).
- SimQ: an asking project's start and end are recorded project events; no scorer reads them and none is worth adding before a shipped world has an informant.

## Files Changed
- src/core/creature_cards.py, self_model.py, strategic.py, worker_protocol.py; src/engine/executor.py, checkpoint.py, checkpoint_schema.py, domain/cognition.py, domain/cognition_extras.py, pipeline_phases/paid_information.py; src/perf/benchmark_record.py; src/systems/strategic_systems/intelligence.py
- docs/mechanics/04_strategic_cognition.md, divergence 2.379, STRAT-229, the digest docs

## Completion Summary
A body asks only when it knows somebody it could ask, once at a time about one thing, and every asking ends. Before, a question nobody could answer started a new asking project every ten ticks until all project places were taken, and the body could no longer choose to eat or sleep. In three days of a town world, bodies that stood on one tile for over 1,000 ticks fell from 20 to 1 and collapses from 9 to 3, with nobody starved.

## Validation Plan

## Docs Update Checklist

## Archive Destination
agent-working/tickets/done/
