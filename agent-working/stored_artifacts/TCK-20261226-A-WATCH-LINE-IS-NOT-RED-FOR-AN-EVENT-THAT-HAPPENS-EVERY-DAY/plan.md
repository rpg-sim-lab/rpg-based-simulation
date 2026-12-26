---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261226-A-WATCH-LINE-IS-NOT-RED-FOR-AN-EVENT-THAT-HAPPENS-EVERY-DAY
date: 2026-12-26
tags: [testing]
---

# Plan

1. `Basis(literals, last_good)` replaces the literals argument of `evaluate`; `watch_section` passes the reference batch's cells.
2. `unjudged` holds a line back when this batch has the `wrong` name and the last good batch has it too, is missing, or cannot be read.
3. History table: add the run id to rows that share a date.
4. One sentence in the delivery guide and the runbook; replace the runbook example.
