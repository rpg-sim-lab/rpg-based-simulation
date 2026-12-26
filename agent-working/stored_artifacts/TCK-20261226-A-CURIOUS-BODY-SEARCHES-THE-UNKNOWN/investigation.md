---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
artifact_type: investigation
tags: [cognition]
---

# Investigation — TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN

Read on 7c5420b14 (PR #1424 branch, not in main). Source reads only; nothing run.

## Ticket and neighbours
- This ticket (todos). Its design source, rpg-designer's page "Three ways per aim", was not found in the repo; only the ticket's Scope is read.
- Asking for news: TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS (not planned here).
- Later users of a ground search: TCK-20261226-A-WOLF-HUNTS-LARGER-PREY-... (PR 2), TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-...

## Facts
- `errand_end` (src/strategy/errand.py:51-61): target not in known places -> `PLACE_GONE` (:56); the act is asked only on arrival; any `propose_target` None -> `WAY_CLOSED` (:61); `_RESTING_ENDS` holds it (:33).
- `propose_target` (src/strategy/destination_suppression.py:162-167) refuses on a pending give-up record or an active navigation experience of the same purpose; it is pure and may be asked by a scorer (`objective_walk_purpose`, src/core/navigation_purpose.py:78).
- Rejection backoff (intelligence.py:1119-1129) does `replace(project, status=ABANDONED)`: no `ended_by`, no tick. The shopping abandon (:1229) is also untyped (not in scope).
- `end_record` (src/core/strategic.py:560) is the one writer of `ended_by`; tests/unit/strategic/test_project_end_sites.py pins callers and ticks.
- Cell walk: `next_search_target` (src/engine/search_cells.py:218) picks the nearest unswept cell, homed bodies inside the leash unless hunger presses. No direction notion exists.
- Cell marks: only `KnownPlacesPhase` writes `SpatialMemory.swept_cells`. The proximity mark needs a hunger project (search_cells.py:422, known_places.py:770). A curiosity walk would mark nothing and walk to the same cell for ever.
- The mark's probe is the body's food diet (`search_probe`, known_places.py:233). Readers of the marks: hunger SEARCH, `look_open`, `next_cell_in_region` (told regions), run_ledger.
- `KnownPlace` (src/core/cognition.py:322) has `last_seen_tick` only: "learned after tick T" cannot be asked.
- Moving position under a constant target id: `_MOVING_TARGET_IDS` / `_target_position_moves` (live_record_route.py:142-154).
- Drive rows with curiosity: cautious_commoner (low), profit_seeker (medium) among those read (data/content/living/drive_profiles.yaml); territorial_predator has none.

## Hazards
- swept_cells is shared with hunger: a mark must still mean "this body perceived the cell, food included", or a curious walk blinds the food search for 2400 ticks.
- Catalog fingerprint changes when values move between families, although behaviour does not.
