---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT
artifact_type: test_plan
date: 2026-12-25
tags: [observability, faction]
---

# Test plan

| Claim | Proof |
|---|---|
| Last member dies, person and wild faction, once, on that tick, with no faction update | tests/integration/observability/test_a_people_whose_last_member_dies_is_reported_extinct.py (red on the old code) |
| Control with one member left | same file (goblin_warband) |
| State hash unchanged | same file: the run with the rule patched out ends on the same hash |
| Real bodies; two factions on one tick sorted; no faction_id; removal; already dead | F-20 to F-22 and three new cases in tests/unit/observability/test_event_extractor_social_faction.py |
| Only extinction cases moved in the pinned corpus | unit_corpus.jsonl regenerated; keyed by test id, 3 changed and 3 added, all faction_extinct or new cases of this file |
