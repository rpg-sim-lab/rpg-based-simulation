---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS
artifact_type: investigation
date: 2026-12-31
tags: []
---

# Investigation: a small push counts over the levels

A level places 12 whole points one by one, each to the largest weight / (points got + 0.5). Every level starts anew, so the rounding is the same every time. An attribute of weight 1 needs a push of about +0.5 for a second point and about -0.5 to lose its only one; everything between vanishes.

By calculation (10,000 bodies, medium wits, taste and chance only, ordinary random numbers; "follows" = correlation of a body's total with its own weights):

| spirit | 5 levels: spread, follows, exactly usual | 10 levels |
|---|---|---|
| fixed 0.5 (today) | 1.3, 0.72, 78 of 100 | 2.5, 0.75, 72 of 100 |
| fresh draw each level | 1.7, 0.85, 35 of 100 | 3.2, 0.92, 19 of 100 |
| stepped draw | 1.6, 0.91, 28 of 100 | 3.1, 0.95, 16 of 100 |

The averages of all six attributes stay within 0.2 points. Strength and endurance follow a little better too (0.96 to 0.97, 0.95 to 0.96). rpg-designer took the stepped draw, 2026-12-31.
