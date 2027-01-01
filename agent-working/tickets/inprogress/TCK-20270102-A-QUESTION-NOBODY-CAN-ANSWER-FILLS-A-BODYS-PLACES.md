---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES
phase: inprogress
date: 2027-01-02
tags: [cognition]
---

# TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES

## Title
A body asks only someone it knows, and once at a time about one thing

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
A lead that turns out false leaves an open question (`UnknownFact`, priority 0.7). `InformationNeedDetector` (`src/engine/domain/cognition_extras.py`) starts an ACTIVE `INFORMATION_SEEKING` project for it on every decision, because the link that should prevent a second one (`seeking_project_id`) is read and never written. Only `paid_information.py` ends such a project, and no shipped world has an informant. Three of them fill all places of a body, and no goal that needs a new place starts until its need escalates.

Measured (urban_political 44, t5600 to 6230, a subagent's count): 24 of 25 living bodies hold three. With at most one each: standing without a goal near the inn 9,411 to 624 body-ticks, meals 9 to 19, collapses 6 to 0.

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

## Validation Plan

## Docs Update Checklist

## Archive Destination
agent-working/tickets/done/
