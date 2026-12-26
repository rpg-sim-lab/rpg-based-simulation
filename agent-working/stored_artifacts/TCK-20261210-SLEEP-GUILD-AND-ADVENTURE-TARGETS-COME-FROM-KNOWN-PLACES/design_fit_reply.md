---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
artifact_type: report
tags: []
date: 2026-12-25
phase: open
---

# Design-fit reply (rpg-planner, on plan d7f8769003d42c70791430779ff9a309950f6ef2)

Verdict: FIT, with two changes to write into the plan before code. No third version to be read.

1. One home for refusals: `KnownPlace.refusals`, one entry per purpose, trade or work included; the old field is read once at load and becomes an entry. Moved canonical digests are accepted, with the pins named before the job. A shape-only commit first. `PlaceRefusal` stays free of anything only about doors.
2. No list of project kinds for "the place is gone": the rule is about the objective (names a building, arrived, not there). A kind left out is named with why.

Also: the holder in the sign has one writer and is never read from afar; one rule for all kinds; the seams are small. The 30 tiles and the refusal window come from data. "Holder not known" and "held by nobody" answering alike is fine, said in the field's text.
