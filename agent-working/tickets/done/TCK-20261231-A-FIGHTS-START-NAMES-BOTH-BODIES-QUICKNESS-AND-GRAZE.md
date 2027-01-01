---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261231-A-FIGHTS-START-NAMES-BOTH-BODIES-QUICKNESS-AND-GRAZE
phase: done
date: 2026-12-31
tags: []
---

# TCK-20261231-A-FIGHTS-START-NAMES-BOTH-BODIES-QUICKNESS-AND-GRAZE

## Title
The event of a fight's start names quickness and graze of both bodies

## Status
DONE

## Tier
hotfix

## Type
observability

## Priority
P2

## Route
R1

## Estimate
Small: two fields and their tests.

## Request Summary
The daily report is to show the power score at a fight's start (rpg-private#2 8250222825). The event `combat_engagement_started` already holds level, health, largest health, attack, defence and species of both bodies. Two of the five stats of the score are missing: quickness and graze chance.

## Scope
1. The snapshot of a body in that event gets `quickness` and `graze`, its final stats at that moment.
2. Unit test: both bodies carry their own values.

## Out of Scope
The score itself: nothing under `src` calculates or reads it. The reason of a fight's start (own ticket). Any change of who fights.

## Acceptance Criteria
- A real blow in a test gives an event with both numbers for both bodies, equal to the bodies' final stats.
- No other field of the event changes.

## Related Tickets
- TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE (reads it)
- TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS (the score)
- TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED (same event, later)

## Related Docs
- `docs/simulation_quality/event_type_coverage.md`

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
`src/observability/hit_events.py`

## Assumptions / Open Questions
- The event is written only for the first hit on a body at full health. A fight begun against a wounded body has none, and a healed body can have a second one. The ticket on why a fight started repairs that; until then the report says it.

## Problem
See the summary.

## Approach
Two final stats read from the combat component.

## Revert Path
Revert the pull request.

## Implementation Notes
The two numbers are added for the start event alone, so the other events that use the shared snapshot do not change. They are not rounded.

## Test Summary
One unit test in the observability tests; the wide checks are in TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS (15,850 unit tests passed).

## Files Changed
- src/observability/hit_events.py
- tests/unit/observability/test_event_shapers.py
- docs/simulation_quality/event_type_coverage.md

## Completion Summary
The event that opens a fight names the quickness and the graze chance of both bodies. Nothing in the game reads them.
