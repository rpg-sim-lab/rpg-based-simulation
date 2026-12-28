---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS
artifact_type: investigation
tags: [cognition]
---

# Investigation — TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS

Read on f2c2ffa19b; nothing run.

- No body-to-body telling exists (cognition_milestone_design.md row "Telling"). That design's section 15 (beliefs, certainty per hop) is C4, not this ticket.
- `KnownPlace` (core/cognition.py:322-355) has no source. Only writer module: engine/known_places.py (`KnownPlacesPhase` :824, starting knowledge :536-576). `_bounded` evicts the oldest `last_seen_tick` per kind, so an old told place can be dropped at once.
- Errand step (strategy/errand.py): `ErrandActSpec(present, at_place, on_the_way, moving, marks_cells)`; `REFUSED` and `TIME_SPENT` rest the target for `rest_ticks` (2400); `ground` is injected because strategy is below engine.
- `ErrandSearch` on `ObjectiveState`: `classes, known_before, until_tick`.
- Curiosity scorer picks the highest bid among `curiosity_settings.options`, ties by row order.
- Language: `cognition_profiles.yaml` has `language_capacity`, `social_reasoning`; no reader in src. The check is specified in the open recruitment ticket (SOC-06), not built.
- `DangerReport` (core/cognition.py:364) has `sense` SEEN/HEARD and no teller; one writer, `DangerReportPhase`; its readers drive the town's answer.
- Not verified: that a walk toward an occupied tile ends adjacent (hence `talk_tiles`, not arrival); check in the scene.
- Duplicate check: the existing ticket is this work; C4 is later and broader. Related: the search ticket, the recruitment-language ticket.
- The knowledge index reads the main checkout; graphify has no graph in this worktree.
