---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER
artifact: test_plan
date: 2026-12-22
tags: [cognition, combat]
---

# Test plan

Nothing has been run. Every run needs a host slot.

## New unit tests (fixtures built from real compiled bodies)
- Kill: one level down; floor `low` still writes the record.
- Loss: exactly the fraction of max hp teaches nothing, one point more teaches; cap `extreme`.
- Loss summed over two attackers of one species; two species in one fight teach two records.
- Kill then loss in one fight: final = prior + 1. Loss then kill: stays. Two kills in one fight: one level. A second fight moves again.
- Every body that damaged the dead one learns; a bystander and a body that dies this tick do not.
- A starvation or hazard death teaches nobody; an opponent with no species teaches nothing.
- `believed_danger_rank`: learned over common knowledge; none gives today's value.
- A small-wits observer's `judge_power` verdict flips after a learned level; a medium-wits observer holding an opponent model does not.
- Merge keeps the last write per key; a `self_model` replacement in the same tick does not drop it.
- Workers cannot write `learned_set`.
- Empty `learned` leaves the canonical dict unchanged; checkpoint from before the fields restores with defaults.
- Presenter shape; campaign carry round trip.

## Through the real tick (both executor routes)
- A wolf kills a person: the wolf holds `danger.human` one level down, and its next judgement reads it.
- A body loses more than half its hp and flees: the record is written on the crossing tick, before the fight closes.

## Architecture
- The writer reads state and returns a typed update; the state is unchanged after `resolve`.
- The raw-reader source test keeps an unchanged allow-list.

## Existing suites
`tests/unit/engine` (fight record, power judgement, apply, checkpoint), `tests/unit/cognition`, `tests/unit/domains/combat_engagement`,
`tests/unit/domains/campaigns`, `tests/integration`, `tests/mechanic_scenarios` including @slow, `tests/architecture`, mypy and the code-health gate.

## Kit
As plan section 10. Hash movement is expected; extinction or people-on-people predation is a stop.
