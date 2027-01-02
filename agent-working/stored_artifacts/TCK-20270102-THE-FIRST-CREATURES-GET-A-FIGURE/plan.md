---
status: historical
layer: architecture
authority: P2
audience: agent
artifact_type: plan
phase: done
date: 2027-01-02
ticket_id: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE
tags: [architecture, rendering]
---

# Plan: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE

## Goal
The first six species of `frontier_living_world` have a figure the viewer can show. Draft opened: rpg-private#2 8305883974. Look approved: 8306357419.

## Steps
1. Registry, one change: keys `figure.<species>`, English names for the 23 terrains, alias `icon.building.guild_hall`, comments that no longer say registry-only.
2. Draft grids, read without colour by two fresh readers each; a weak one is drawn again.
3. The owner sees all six on real ground.
4. Same pixels as Aseprite sources through the drawing tools, intake, draft set `figures-v1`.
5. The owner adopts; build; release `rc-0013` = rc-0012 entries unchanged plus six.
6. Tests, catalog facts, measured sizes, sample map evidence, strict Aseprite run.

7. The simple picture process (rpg-private#2 8306865976): `tools/visual_assets_approve_set.py` runs the store's own steps in order, `test_newer_releases.py` is the one rule for releases, the process is in `docs/assets/store_contract.md`.

## Not in this ticket
Orc, elf and spirit (after the first six), animation, other facings, role marks.

## Design fit
No new record, mechanism or seam: a new family uses the existing registry, draft, adoption and release path.
