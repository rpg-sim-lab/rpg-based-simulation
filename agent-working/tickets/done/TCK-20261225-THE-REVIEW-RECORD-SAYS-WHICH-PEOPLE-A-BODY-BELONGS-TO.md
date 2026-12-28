---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-REVIEW-RECORD-SAYS-WHICH-PEOPLE-A-BODY-BELONGS-TO
phase: done
date: 2026-12-25
tags: [observability, live-map]
---

# TCK-20261225-THE-REVIEW-RECORD-SAYS-WHICH-PEOPLE-A-BODY-BELONGS-TO

## Title
The review record says which people a body belongs to

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 12; src S; layers 2

## Request Summary
The first reader of the review page took a robbery for a defect: the "human scouts" 14 to 17 of the 40-tick fixture are bandit scouts and the merchants are the merchant league, but the record holds only kind and occupation.

## Scope
The record carries each body's faction id and the header its names; the page and the text reader show the people by name or plain id and tell two peoples apart in the world view and the body panel. A file without the field reads as before, with "people unknown".

## Out of Scope
The archetype (an untyped property), the legacy faction enum, any new state.

## Acceptance Criteria
- Each body's content faction id is in the record, written again when it changes; nothing new is hashed or stored in state.
- Both readers show the name or the plain id; the page tells two peoples apart in the world view and the body panel.
- An old file reads as before and says "people unknown"; the committed fixture is not edited; a new small one comes from a real run.

## Related Tickets
TCK-20261224-A-REVIEW-PAGE-PLAYS-BACK-A-COMPLETED-RUN-FOR-THE-WORLD-OR-ONE-BODY; TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

## Related Docs
docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-THE-REVIEW-RECORD-SAYS-WHICH-PEOPLE-A-BODY-BELONGS-TO/

## Related Code Areas
src/observability/review_record_rows.py; tools/rpg_measure/review_record_reader.py; frontend/src/lib/reviewRecord/; frontend/src/review/

## Assumptions / Open Questions
The id is set when a body is created and no code changes it today; it is still a body field, so a later change would be recorded. The party rules change the legacy faction enum, which the record does not hold.

## Durable state, lifecycle and clocks
None: the record is an observation output.

## Problem
A viewer cannot tell two peoples of one kind apart.

## Approach
One body field and a header name table; schema stays 1 because readers ignore unknown fields.

## Revert Path
Revert the PR.

## Implementation Notes
`faction_id` is a body field and the header holds `peoples`; schema stays 1. The page marks each body with a white-edged square of its people's colour, on the page only, not the live map.
## Test Summary
Frontend 405 passed, build and lint clean; mypy_gate, code health and import contracts clean; unit infra 5827, observability/api/architecture 611, docs/static 316, doc-reader pins 122, tests/tools 9439 passed. A 2400-tick run played in the page and names the peoples; the field and names add 25 KB to 1.38 MB (1.9%), and 2.3 KB to the 48 KB fixture.
## Files Changed
The recorder and its rows, the text reader, the page's reader, timeline, scene, overlay and app, their tests, one new fixture, docs/observability/review_record.md.
## Completion Summary
Two peoples of one kind can be told apart in the world view, the body panel and the text reader; an old record reads as before with "people unknown".
