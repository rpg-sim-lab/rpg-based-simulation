---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
artifact_type: investigation
tags: []
---

# Investigation: what a replay holds and what the three views need

Read with `cat` and `jq` on the equality FLW s42 5000-tick base replay and the ten prototype scripts in `/mnt/data2/rpg-measure/lead-u24/entity_lives/`.
- A replay dir is `manifest.json` plus `chunk_NNNN.json` (51 chunks, 479 MB), each a JSON list of REFINED_UPDATE and TICK_END records. Each REFINED_UPDATE carries `payload.update.entity_updates` (per-body navigation, strategic, combat, biological, identity, inventory, lifecycle, social, property_updates), `groups_add_or_update`, `rejection_events`.
- From the chunks alone: positions, goals (`target_purpose_set.project_kind`), movement mode, concerns, blockers, beliefs, objective, hits, kills, meals, sleeps, XP, levels, transfers, deaths, pregnancies, groups.
- NOT in the chunks: regions (bounds, kind, hazard), buildings, each body's kind and archetype, end-state needs, rejected alternatives and their scores. The first four come from the run's `<name>.canonical.json.gz`, which sits beside the run directory, hence the optional `--state`. The prototype's `kinds.json` source was never found; the tool reads kinds from `--state`, or from `entities_add` / `kind_set` when a chunk has them (both were empty in the chunks 0, 10 and 30 checked).
- `decision_trace.jsonl` (src/observability/cognition/decision_trace_writer.py) holds adventure-route scores per entity and tick (`routes[].route_kind/score/selected`), not every goal.
- No `src` import is needed at run time.

## Closed (written at close, 2026-12-07)
The ticket is done; see its Completion Summary. This file stays as written during the work.
