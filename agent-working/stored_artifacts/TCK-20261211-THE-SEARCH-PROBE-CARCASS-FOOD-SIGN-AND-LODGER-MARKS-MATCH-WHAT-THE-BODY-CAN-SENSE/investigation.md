---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE
tags: []
---

# investigation

Written after the code (2026-12-12), from the reads, the test runs and the fresh-eyes review.

## Findings
- Probe distance (item 1): NOT REPRODUCED for centre marks. Side + mark is the worst-case Manhattan distance from a centre mark to the cell's far corner (pinned by a brute-force test).
- Carcass sign (item 2): reproduced. Any stack showed food. Now only a food item does.
- Lodger marks (item 3): reproduced for the proximity mark. Proximity and arrival marks are now skipped for a lodger.
- 5a: not reproduced. 14 species read; no coin keeper has a diet with nothing searchable. Pinned by a test, no shared helper.
- 5b: reproduced (future-dated refusal locked; with_refusals ignored the settings passed). The fresh-eyes review found the first fix incomplete: a fresh refusal was dropped against a future held tick. Fixed.
- 5c: not reproduced. known_work_place already drops a refused workplace. A workplace never visited is judged by its sign, by design.

## Found, not fixed here (for rpg-planner)
- A carcass with non-meat food (for example bread) and no meat left still shows food to a meat eater; `_usable_carcass` never reads items (older).
- A snap mark within `search_mark_tiles` of the centre is not PARTIAL, yet its far corner can be 11 tiles from the body, one more than the probe asks (older; a miss there would count as `unexplained`).
- `_nearest_known_building` reads the global settings; it takes none, so no wrong behaviour today.
