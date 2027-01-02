---
status: active
layer: architecture
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# Investigation: names and aliases in the export

- `export-runtime` already has three optional files (`--atlas`, `--animation`, `--slices`). Each is made by a small module of the store from a typed record and added to the same all-or-nothing output. `slices.py` and its record are the pattern to follow.
- The registry is loaded inside the export and its hash is checked against the release, so the names always belong to the release. Editing the registry, even a comment, makes rc-0012 unexportable: the stale "REGISTRY-ONLY" comments there stay until the next release (ticket of the first figures).
- 94 keys, 8 aliases. An alias points to a key, never to another alias. 23 terrains have no English name.
- rc-0012 holds a picture for every key an alias points to today, so the case "target without a picture" needs a small made-up catalogue in the test.
- Every file under the store folder is part of the guarded set of the Aseprite proof, so the proof goes stale with this change and is run again by asset-planner.
