---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE
tags: []
---

# plan: probe distance, carcass food sign, lodger marks (+ review items 5a-c)

PLAN ONLY, no code. Read at main 32d19a475 (inspected, nothing executed). Branch search-probe-matches-senses, off main; the starving-body branch waits and merges main after this lands (planner ruling 2026-12-11).
Every item is test-first: the test is written and must FAIL on the old code before the fix; an item whose test passes on the old code is recorded as "not reproduced" and gets no src change.

## 1. Probe distance (review item 1)
Read: `_class_perceived` passes distance = reach = side + mark (10). The gate takes `distance` as the Manhattan falloff and `reach` as Chebyshev (touch only, <= TOUCH_REACH). The mark test (`search_cells._proximity_mark`) is Manhattan: a body within `search_mark_tiles` (2) of the cell CENTRE; the centre-to-far-corner Manhattan is side (8), so the worst case is side + mark = 10 Manhattan = the value passed. So for a centre mark the probe distance is already the true worst-case Manhattan, and the reviewer's "2x" does not hold; the Chebyshev `reach` of 10 only matters for touch and never grants it.
The real gap is the SNAP mark (body within mark of the snapped target, which can sit anywhere in the cell): its far corner can be up to 2 x side + mark away. That is the existing PARTIAL mark (`is_partial_mark`, info only).
Plan: (a) test the centre-corner case with a gate stub (Manhattan passes at 10, fails at 11) pinning that the probe asks for exactly side + mark Manhattan; (b) one test that a body at the worst centre-mark position truly perceives the far-corner place through `perceive_places`. If both pass, item 1 is NOT REPRODUCED for centre marks: no code change, only the pinning tests and a docstring line naming the Manhattan meaning and that `reach` carries no touch here. Snap marks stay PARTIAL (info), as today. I report this finding to rpg-planner before touching the probe.

## 2. Carcass food sign (item 2)
`carcass_sign`: `food_visible` true for any stack with quantity > 0; `corpse_goods` turns every non-coin, non-meat stack into a ground item, so a gear-only carcass shows food. Fix: `food_visible` only when some stack with quantity > 0 has `food_class(item_id) is not None` (the check `node_sign` and the diet readers use). Tests: gear-only carcass false, meat carcass true, mixed true, empty false. Expected digest move: bodies stop walking to gear-only carcasses.

## 3. Lodger marks (item 3)
`_known_places_write` runs `marks_for` for a lodged body (perceive, arrival, gone and refusals each return empty for a lodger; marks do not). Test first: a lodged body on an active hunger project at a due tick with a passing probe; assert no mark written. If it marks, add `e.navigation.lodged_in is None` to the marks inputs (perceived_now False, no proximity mark; give-up marks stay as their record rule says, to be checked in the test). If it does not, record "not reproduced".

## 4. Review items 5a-c
- 5a: `_known_places_write` calls `search_probe` with no extra classes while `_search_step` adds CLASS_BUILDING for an EARN search, so a coin keeper with no searchable diet class gets SEARCH but no marks. First a data read (no run): do any kinds keep coin with an empty searchable diet? If none, record "dead today" and add a test that pins the two calls to one extra-classes rule (one shared helper). If one exists, use the shared helper in the marks pass.
- 5b: a `refused_tick` later than `state.tick` (hand-built or loaded) keeps the place locked past the window: treat a future refusal as not locked (`_open_to_try`). Test with a future tick. Also `with_refusals` and `_nearest_known_building` read the global `perception_settings()`: pass the settings in (default the global); test with a non-default window.
- 5c: `_search_blocker` counts a known workplace that cannot pay as "blocked only by a threat". Test first with a known workplace the door refused. If real, the blocker needs the same refusal window as the work step (`_open_to_try`); if not reproduced, record it.

## 5. Docs and proof
Bible 04 s5 sentences (carcass sign = food only; the probe distance meaning), the parity row text, intentional_divergences 2.265 if it names the sign, mechanisms.yaml known_places entry if text changes; `make knowledge-index-update` and the registry per close rules.
Proof: unit tests (tests/unit/engine, tests/unit/ai), mypy FIRST in a clean archive with no PYTHONPATH, code-health gate, tests/architecture; then the 3 gate worlds base vs head only if items 2/3 changed code (digest move named by cause; hunger rows; S2a rows; F2 = 0), slot asks to rpg-planner. SimQ: none.
Limits to state in the PR: item 1 is probably not a defect; snap marks stay PARTIAL; item 4 of the review (perf of `_candidates`) is a flag only (owner 11-30).
