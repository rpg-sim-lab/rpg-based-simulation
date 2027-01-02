---
status: historical
layer: architecture
authority: P2
audience: agent
artifact_type: test_plan
phase: done
date: 2027-01-02
ticket_id: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE
tags: [architecture, rendering]
---

# Test plan: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE

- rc-0013 = rc-0012 entries byte-identical plus the six figures, nothing else.
- Every figure is 16x24, one frame, with one slice `figure` and pivot (8, 23); its artifact equals the adopted source.
- Registry: 100 keys, 9 aliases, a label for every terrain and figure; `guild_hall` leads to a picture in the names export.
- Updated pins: catalog facts, atlas, byte reproducibility, sample map, key usage.
- Strict Aseprite run, `tests/visual_assets`, `tests/docs`, `tests/architecture`, `tests/static`.
