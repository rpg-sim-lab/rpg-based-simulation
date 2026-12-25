---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TIGHTEN-THE-CEILINGS-LEFT-SLACK-IN-INTELLIGENCE-PY-AND-THE-CLI-PARSER
artifact_type: investigation
tags: [testing]
---

# Investigation

On main 0fc9a4713, `tighten` would lower or remove rows in the CLI parser, `inventory.py`, the engine apply, combat, interaction and spatial-query modules, `event_shapers.py` and `intelligence.py`. Nine rows read as gone. Six are in `inventory.py` (held). The other three are paid off, not renamed: `AgencyShaper.shape` still exists at 79 lines, and its module's `BLE001` and `spatial_query.py`'s `F821` no longer fire.
