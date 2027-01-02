---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE
phase: done
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE

## Title
The first creatures get a figure

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 30; src 0; layers 1

## Request Summary
No species has a figure; the viewer draws stand-ins. Nine species cover every run record that was read.

## Scope
1. First six, from `frontier_living_world`: human, goblin, wolf, spider, undead, small_plant_eater. Orc, elf and spirit are a later batch: the owner opened the first six only.
2. Keys `figure.<species>`, 16x24, foot point as pivot, one facing, still.
3. In the same registry change: English names for the 23 terrains, the alias `guild_hall` (after a check of the picture), the comment that calls the aliases registry-only.
4. One draft set, a blind check, the owner's review, a new release.
5. The simple picture process the owner chose while this ran (rpg-private#2 8306865976): one command that adopts and releases, one general release test instead of hand-kept counts, a picture batch as tier `hotfix`.

## Out of Scope
Animation, more facings, held weapons, the other five species, the small heads for the HUD.

## Acceptance Criteria
- Each species is recognised in grey, without its colour, by two fresh readers; a misread one is drawn again.
- All are seen side by side on real ground before the owner is asked.
- The pictures already released stay pixel-identical in the new release.

## Related Tickets
- TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES (before this one)
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (reads the result)
- overlap scan: 2 hits, none duplicate (one adds record fields, one is about movement at a door)

## Related Docs
- docs/architecture/visual_asset_foundation_adr.md (D26)
- docs/viewer/viewer_wiring_plan.md (section 4)
- docs/viewer/live_map_design.md (section 3)
- docs/assets/icon_style_guide.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE/

## Related Code Areas
visual_assets/catalog/definitions/visual_keys.yaml, visual_assets/drafts/

## Assumptions / Open Questions
Ordering real art is the owner's word; asset-planner asks. He adopts and releases.
Opened by the owner: rpg-private#2 8305883974 (drafts), 8306357419 (look approved).

## Durable state, lifecycle and clocks
sources, adoptions and one release record, written once by the store's own commands; no clock

## Problem
Without figures a watcher cannot tell a wolf from a goblin at a glance.

## Approach
Draw with the Aseprite tools as a draft set; the species is the main picture because about one body in six has no job.

## Revert Path
Keep the older release pinned in the viewer; releases are never deleted.

## Implementation Notes
- The owner approved the look (rpg-private#2 8306357419), ran `adopt-set` himself (`sa-3f66be2e6c49064d`) and approved rc-0013 (8306865976).
- rc-0013 is rc-0012's 116 entries unchanged plus the six figures.
- `tests/visual_assets/adopted_facts.py` keeps the facts up to rc-0012 frozen and reads later sets from the owner's adoption records; `test_newer_releases.py` holds the one rule.
- The `hotfix` reading was agreed by agent-working-designer-u24 on 2027-01-02.
- Limit: spider and wolf are hard to tell at real size. The wolf's eye and tail and the spider's height were touched up after the last blind check; the owner saw the final pictures, no new reader did.

## Test Summary
- Blind check in grey, two fresh readers per figure: all six named right (table in investigation.md).
- Strict Aseprite run: 215 of 215 passed, proof record renewed.
- `tests/visual_assets`, `tests/docs`, `tests/architecture`, `tests/static`, after merging main: 3142 passed, 3 skipped, 1 expected failure.
- New: `test_newer_releases.py` (the rule, with planted faults), `test_approve_set_tool.py`.

## Files Changed
visual_assets/ (registry, draft set, adoption, rc-0013), tools/visual_assets_approve_set.py, tools/visual_assets_sample_map_render.py, tests/visual_assets/, docs/assets/

## Completion Summary
Six species have a released figure, every ground type has an English name, `guild_hall` leads to the guild picture. The next picture batch needs one owner command and no edited test.
