---
status: active
layer: architecture
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# Plan: the same ground in both clients

## Steps
1. `visual_assets/ground/ground_rules.json`: format version, seed, border depth, tile size, the three mask keys, `border_order` (lowest first) and `hard_edged`, each terrain as name and pick number, and the two hash texts as templates.
2. `visual_assets/ground/ground_test_values.json`: picks of a variant (key, cell, values, result; negative and large cells, an alias target) and small named maps written in terrain NAMES with the border pieces of every cell in draw order (neighbour, kind, turn, variant): one edge, inner corner, outer corner, three terrains at one cell, a hard-edged terrain, the map edge, an unknown terrain name, no inner-corner picture (falls back to two edges).
3. `tests/visual_assets/ground_reference.py`: a small second implementation in Python, written from the AM5-B rules page and the two rule comments, NOT by running the web code. It computes the test values; a test checks that the committed file equals its output.
4. Python tests: every `terrain.*` key of the registry is in exactly one of the two lists; names and numbers are unique; order and lists equal the AM5-B page.
5. Web test (new file beside the existing ones): `TERRAIN_PRIORITY`, `CRISP_TERRAINS`, `BORDER_DEPTH`, `DETAIL_SEED`, `MASK_KEYS` and the tile names equal the data file; `pickDetail` and `borderOverlays` give every test value. The web code itself does not change.
6. Docs: a short section in the store contract, with the rule about the neighbour's variant and the owner's rule.

## Scope guards
No change of look, order, seed or web code. No existing web test is edited.
