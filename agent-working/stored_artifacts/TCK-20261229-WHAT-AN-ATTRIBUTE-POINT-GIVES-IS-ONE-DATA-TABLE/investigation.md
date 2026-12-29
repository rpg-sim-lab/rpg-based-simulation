---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read in the code on 2026-12-29; nothing run.

- One function in core turns attributes into parts of health, attack, defence and dodge. The derivation in progression and the residual at spawn are its only users.
- Core may not read content, so the rows come in as an argument. Eight makers of bodies in the source say that their stats are final: four in the generator, two in the archetype factory, the world compiler, the spawner. All may read content. Three test files do so too.
- Agility and strength have two more uses in the derivation, the bar's speed and the cost of a step. The walking clock and the graze change replace both; they stay.
- The content file of attributes lacks vitality, spirit and wisdom, so names are checked against the body's attribute record.
- Content families have a settled form: one file, a schema class, a reader module, a row in the matrix of settings.
