---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-REVIEW-RECORD-SAYS-WHICH-PEOPLE-A-BODY-BELONGS-TO
artifact_type: test_plan
date: 2026-12-25
tags: [observability, live-map]
---

# Test Plan

- Recorder: the header names the factions; a body carries its own, null with none, written again only on a change.
- Text reader: name, plain id and "people unknown"; a change is a line.
- Page: the same names; two peoples of one kind are counted and marked apart; an old file has no mark.
- Old file: the committed fixtures are not edited and stay the old case.
- New fixture: a small real run with a bandit and a merchant, added to the timelines both readers share; file size compared.
