---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-REVIEW-RECORD-SAYS-WHICH-PEOPLE-A-BODY-BELONGS-TO
artifact_type: plan
date: 2026-12-25
tags: [observability, live-map]
---

# Plan

1. `faction_id` is a body field, so it is written on a key row and again if it ever changes. The header carries `peoples`, faction id to name, from the content catalog.
2. `schema` stays 1: both additions are fields a reader may ignore.
3. Both readers show the name, else the plain id, else "people unknown". The page counts bodies by kind and people, and marks each body with a square of its people's colour.
4. Design-fit: not triggered. No durable record in state, no shared mechanism, no cross-domain seam: an observation file gains two fields.
