---
status: active
layer: architecture
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# Test plan: names and aliases in the export

- No switch: no `names.json`, and manifest and pictures byte-identical to the export with the switch.
- The real release rc-0012 exports with `--names`; each of `plain`, `ruin`, `river` (ground), `shop` (building), `camp`, `dungeon`, `lair` (places) leads by prefix, key, alias to an entry of the manifest.
- Every registry key is there once; every alias of the registry is there once; values equal the registry's.
- An alias whose target has no picture in the release is listed, with the fallback of its target (made-up catalogue).
- A key without an English name has no `label` field.
- The record refuses: a doubled key, a doubled alias, an alias that is also a key, unsorted entries.
- Two exports give the same bytes.
- Run by asset-planner: the strict local Aseprite proof, `tests/visual_assets`, `tests/tools`.
