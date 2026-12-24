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
- Designer's four: a band-2 body kills a medium kind, no move; a band-1 body, one level down; two attackers 60/40, only the first learns; a costly
  win (dealt and taken both decisive), one level up.
- Loss: exactly the fraction of max hp teaches nothing, one point more teaches; no rise when the level is above own band; cap `extreme`.
- Kill: floor `low`; a move that changes nothing still writes the outcome.
- Loss summed over two attackers of one species; two species in one fight teach two records.
- Kill then loss: loss rule from `level_before`. Loss then kill, and two kills: one move. A second fight moves again.
- One-blow kill and a first-tick crossing (projection). A body at 40% hp killed by a hit worth 80% of its max hp teaches nothing.
- Healing: two bodies that each dealt more than half both learn.
- A bystander, a body that dies this tick, a starvation or hazard death, an opponent with no species: nothing.
- `believed_danger_rank`: learned over common knowledge; none gives today's value.
- A small-wits observer's `judge_power` verdict flips after a learned level; a medium-wits observer holding an opponent model does not.
- F1: learn, then contradict a lead on a LATER tick, and the belief survives; same for `knowledge_model.assimilate`; a worker bundle cannot set `learned`.
- F2: a carried survivor at episode tick 0 learns again.
- F4: a checkpoint from before the three fields restores with defaults, both knowledge copies; one with no `fight_record` field too.
- F5: extend `test_the_event_shapers_emit_nothing_new_for_a_routed_blow` to a learner, with and without a blow this tick.
- Merge keeps the last write per key; a `self_model` replacement in the same tick does not drop it; workers cannot write `learned_set`.
- Empty fields leave the canonical dict unchanged. Presenter shape; campaign carry round trip.

## Through the real tick (both executor routes)
- A wolf kills a person it dealt most of the damage to: the wolf holds `danger.human` one level down (from its own band up), and its next judgement reads it.
- A body loses more than half its hp and flees: the record is written on the crossing tick, before the fight closes.

## Architecture
- The writer reads state and returns a typed update; the state is unchanged after `resolve`.
- The raw-reader source test keeps an unchanged allow-list.

## Existing suites
`tests/unit/engine` (fight record, power judgement, apply, checkpoint), `tests/unit/cognition`, `tests/unit/domains/combat_engagement`,
`tests/unit/domains/campaigns`, `tests/integration`, `tests/mechanic_scenarios` including @slow, `tests/architecture`, mypy and the code-health gate.

## Kit
As plan section 10. Hash movement is expected; extinction or people-on-people predation is a stop.
