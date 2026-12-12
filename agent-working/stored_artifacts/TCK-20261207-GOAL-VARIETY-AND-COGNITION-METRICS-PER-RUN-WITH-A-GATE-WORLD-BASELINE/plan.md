---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
artifact_type: plan
tags: []
---

# Plan: goal-variety and cognition metrics per run

Source: the plan sent to rpg-planner (a2_plan.md, section 9 update). Rulings: goal time per body from one target_purpose_set to the next, span ends at death or run end, literal none and no-goal-set kept apart, directives as unique ids, beliefs/facts from the end state, combat its own class.

## 3. Design
- New module tools/rpg_measure/cognition_metrics.py (standard library only, no src import, AST test like A1), plus CLI `python -m tools.rpg_measure.cognition_metrics --replay <dir> --state <gz> --out <dir> --label ...`.
- One pass over the replay via A1's reader; one pass over the state. Output deterministic, no timestamps, no absolute paths: `cognition_metrics.json` and `cognition_metrics.md`.
- Metrics: (1) time share per goal kind; (2) survival vs ambition share, via a classification table of goal kinds kept as DATA (a small YAML/JSON next to the tool, listed in the md, unknown kinds shown as "unclassified", never guessed) — the table goes to the designer for review; first cut: survival = stabilize, hunger, fatigue, fighting, clearing a block, back to town; ambition = quest, investigate, career change, guild, travel; harvesting = work (own bucket, so I do not decide it); (3) distinct goal kinds per body and bodies holding one kind; (4) directive kinds and counts (from the strategic channel's directives); (5) beliefs and known facts per body (state); (6) within-kind divergence: coefficient of variation of attributes, aptitudes and personality per kind (state), plus goal-mix spread per kind (chunks).
- No targets, no pass lines, no CI gate, no behaviour change.


## Change (2026-12-07, approved by rpg-planner)

- Primary goal time is the project the body holds. Movement purpose is a second, labelled table. Brief section 2 measured movement purpose.
- Kind strings outside `ProjectKind` are reported, not fixed here.
- Follow-up (separate ticket, filed by rpg-planner): the three-view review labels movement purpose as goals.

## Later changes (2026-12-07)

- Added the "projects created by kind vs ever held as current" table.
- Split `compute`, `render_md`, `state_metrics` and `_read_update` into helpers; no behaviour change.
- The 3-world baseline moved out of this ticket (rpg-planner ruling).
