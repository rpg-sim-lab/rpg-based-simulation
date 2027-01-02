---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-ORC-ELF-AND-SPIRIT-GET-A-FIGURE
phase: done
date: 2027-01-02
tags: [architecture, rendering]
---

# TCK-20270102-THE-ORC-ELF-AND-SPIRIT-GET-A-FIGURE

## Title
The orc, elf and spirit get a figure

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 30; src 0; layers 1

## Request Summary
Orc, elf and spirit were left out of the first six figures; the viewer still draws stand-ins for them.

## Scope
1. Keys `figure.orc`, `figure.elf`, `figure.spirit`: 16x24, foot point as pivot, one facing, still.
2. One draft set `figures-v2`, a blind check, the owner's look, the next release.
3. The viewer's two release lines.

## Out of Scope
Animation, more facings, held weapons, the other species, any older picture.

## Acceptance Criteria
- Each species is recognised in grey by a fresh reader; a misread one is drawn again.
- The owner sees them on real ground.
- The pictures already released stay unchanged in the new release (`test_newer_releases.py`).

## Related Tickets
- TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE (the first six)

## Related Docs
- docs/assets/store_contract.md ("The simple picture process")
- docs/assets/icon_style_guide.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
visual_assets/catalog/definitions/visual_keys.yaml, visual_assets/drafts/, viewer/art/release.json

## Assumptions / Open Questions
Opened by the owner: rpg-private#2 8308225362 (drafts), 8308292947 (look approved).

## Durable state, lifecycle and clocks
sources, adoptions and one release record, written once by the store's own commands; no clock

## Problem
Three species that appear in recorded runs had no figure.

## Approach
The simple picture process: blind check, one look by the owner, one owner command, one release.

## Revert Path
Revert the PR as a whole: the registry, the release and the viewer's pin move together.

## Implementation Notes
- The first elf was blond; in grey its hair and face were one tone and a reader saw a gnome. Redrawn with dark hair.
- Colours from `icons-v1`, plus the skin colour already allowed for the human.
- Limit: at real size the orc's green body comes close to grass and forest; its outline holds.

## Test Summary
- Blind check: the orc and the spirit were named right with high confidence in grey and in colour. The elf failed once in grey; after the redraw a new reader named it with high confidence. Only the ear tips were joined after that, and the owner saw the final pictures.
- `tests/visual_assets`, `tests/docs`, `tests/static` and the viewer tool tests: 2965 passed, 3 skipped, 1 expected failure.
- rc-0014 holds rc-0013's 122 entries unchanged plus the three figures; its export works.

## Files Changed
visual_assets/ (registry, draft set, adoption, rc-0014), viewer/art/release.json, tests/tools/test_viewer_get_art.py (release name), docs/assets/

## Completion Summary
Orc, elf and spirit have a released figure, and the viewer uses rc-0014. The owner approved the look once and ran one command.
