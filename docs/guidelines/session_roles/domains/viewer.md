---
status: active
layer: ai
authority: P2
audience: agent
tags: [ai, process-improvement, governance]
---

# Session domain: viewer

Source of the viewer part of a role card. Ownership and routes come from `registries/session_roles.yaml`
and are not restated here. Only `## Card` is injected.

## Card
Domain: viewer (the Godot program that shows the world: map, camera, HUD). The simulation decides everything; the viewer only shows it. One drawing core and one HUD for a finished run and a live game: only the clock differs. Plan: docs/viewer/viewer_wiring_plan.md. New facts come from rpg-planner, sprites from asset-planner. Setup only (plans, design page, tickets) until the owner opens the building.

## Cites

Decisions this card names, as `short_name -> path[#section]` (vocabulary: `registries/session_decisions.yaml`). Not injected. `none` when the card names no recorded decision.

- viewer_wiring_plan -> docs/viewer/viewer_wiring_plan.md
