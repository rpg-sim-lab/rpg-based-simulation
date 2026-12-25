---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261216-A-SPECIES-RELATION-LOWERS-AN-UNLABELLED-ENEMY-PAIR-TO-THREAT
artifact_type: plan
tags: []
---

# Plan: species escalation only raises a resolved label

1. In `project_relation`, resolve the alignment fallback before the species step. The species step moves into the private `_species_escalation` and returns a value only when it raises.
2. Records: a raised pair keeps confidence 1.0 and only the species record, as before. A pair the fallback decides carries 0.5 and `legacy_fallback`. A species record is no longer added when the entry raised nothing.
3. ch02 wording; the stale race_relations names in content_semantics_contract.md.
4. File TCK-20261225-INVADER-ALIGNMENT-RATES-WILD-FAUNA-AND-NEUTRAL-BODIES-AS-ENEMIES; change no data.

Agreed by rpg-planner (go relayed by rpg-planner-ubuntu, confirmed by codebase-planner). Design-fit: not triggered (no new caller, mechanism or saved field). No parity or divergence edit; the PR body names SOC-257. The ticket's SimQ/anchor measurement is replaced by CI, one real-kernel scenario with a control and one review (#1093 8024911069).
