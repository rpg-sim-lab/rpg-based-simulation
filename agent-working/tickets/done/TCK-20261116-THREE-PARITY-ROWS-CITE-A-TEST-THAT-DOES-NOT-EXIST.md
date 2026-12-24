---
status: historical
layer: compliance
authority: P2
audience: agent
ticket_id: TCK-20261116-THREE-PARITY-ROWS-CITE-A-TEST-THAT-DOES-NOT-EXIST
phase: done
date: 2026-11-16
tags: [documentation]
---

# TCK-20261116-THREE-PARITY-ROWS-CITE-A-TEST-THAT-DOES-NOT-EXIST

## Title
Three verified parity rows (COMB-351, STRAT-280, TOWN-019) cite a test file or node that does not exist on main, so their stated proof points at nothing

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Request Summary
agent-working-planner's docs-truth measurement (draft F3b) named three rows whose test node is gone. rpg-planner-ubuntu checked each at origin/main db6b4579d:
- **COMB-351** (`docs/parity_ledger/combat_movement.yaml`:4915) cites `tests/unit/tactical/testflight_weighs_free_swing.py`. That's a typo: the file is `tests/unit/tactical/test_flight_weighs_free_swing.py`. It was introduced in #854 (cf27795cb).
- **STRAT-280** (`docs/parity_ledger/strategic_cognition.yaml`, test_path line about 4521) cites `tests/unit/ai/test_need_pull.py`. That path doesn't exist; the file is `tests/unit/engine/test_need_pull.py`.
- **TOWN-019** (`docs/parity_ledger/town_resource.yaml`:233-235) cites three nodes:
  - `tests/unit/world/test_building_interaction_contract.py::test_building_interaction_inn_rest_recovery` exists.
  - `tests/unit/world/test_recovery_class_hall.py::test_class_hall_inn_rest_recovery` and `::test_home_upgrade_blocker` are gone. The file was deleted in #472 (c826c873d, "delete dead inn.py and home.py"), and neither test name exists anywhere under tests/ on main.

Filing only. Dispatch needs an owner go.

## Scope
1. COMB-351: correct the path to `tests/unit/tactical/test_flight_weighs_free_swing.py`. Exact-line edit.
2. STRAT-280: correct the path to `tests/unit/engine/test_need_pull.py`. Exact-line edit. First confirm that the file tests what the row claims (need_pull escalation, REST_IN_PLACE).
3. TOWN-019: remove the two deleted nodes from test_path. Then decide what the remaining node proves against the row's text:
   - If the row's claim needs class-hall or home-upgrade coverage that no test now gives, STOP and ask rpg-planner (u24). It rules whether the row narrows its text and support_boundary, gets a new test, or changes status.
   - Don't change status without that ruling.
4. Prove that each corrected node collects: `pytest --collect-only -q <node>`, capped.
5. Edit by exact line, not through a full-file rewrite. Show `git diff --stat`, then `tools/parity_ledger_writer.py --check`.

Added on 2026-12-24 by rpg-planner's ruling and rpg-planner-ubuntu's messages:
6. STRAT-280: also cite the two existing tests that cover its REST_IN_PLACE and present-threat clauses.
7. TOWN-019: `text`, `v2_evidence`, `test_path` and `support_boundary` as ruled, plus one new test and one added assertion in `tests/unit/engine/test_biological_needs.py`.
8. TOWN-029: `status` unsupported, `v2_evidence` and `support_boundary` as ruled.
9. `docs/engine/known_limitations.md` 1.2 "Town Buildings": which building serves which action.
10. WORLD-120: one Scope line in TCK-20261222-DOCS-AND-PARITY-STILL-DESCRIBE-THE-RETIRED-HUMANOID-REPRODUCTION-PATH-AS-LIVE (that ticket stays open).
11. Close the duplicate TCK-20261115-THREE-VERIFIED-PARITY-ROWS-CITE-A-TEST-FILE-THAT-DOES-NOT-EXIST with a disposition.

## Out of Scope
- The list-form schema change (TCK-20261116-PARITY-TEST-PATH-BECOMES-A-LIST, which lands after this).
- Any other row; the 1,210 untested rows (TCK-20261114-PARITY-LEDGER-TEST-PATH-ERRORS-REMAIN-IN-SEVEN-FILES).

## Acceptance Criteria
1. Each of the three rows' test_path entries collects on main: show the `--collect-only` output.
2. The ledger diff touches only COMB-351's and STRAT-280's test_path lines, and the TOWN-019 and TOWN-029 lines the ruling names. Outside the ledger it touches only the items in Scope 7 and 9 to 11, and this seat's monitoring rows.
3. TOWN-019's coverage question is answered by rpg-planner (u24)'s ruling, recorded word for word in the ticket, or the class-hall and home claims are still tested by a named existing test.
4. The parity ledger tests pass, capped: `tests/tools/test_parity_ledger_schema.py`, `tests/tools/test_parity_ledger_check.py` and `tests/codebase/test_parity_ledger_schema_gate.py`.

## Related Tickets
- TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE (COMB-351's origin, #854)
- TCK-20261116-PARITY-NEW-ROW-TEST-PATH-RATCHET-REPORT-ONLY (agent-working; found the three)
- TCK-20261116-PARITY-TEST-PATH-BECOMES-A-LIST (lands after)

## Related Docs
- docs/parity_ledger/combat_movement.yaml
- docs/parity_ledger/strategic_cognition.yaml
- docs/parity_ledger/town_resource.yaml

## Related Stored Artifacts
None.

## Related Code Areas
- tests/unit/tactical/test_flight_weighs_free_swing.py
- tests/unit/engine/test_need_pull.py
- tests/unit/world/test_building_interaction_contract.py

## Assumptions / Open Questions
- TOWN-019 may need an rpg-planner (u24) ruling (Scope 3).

## Problem
Three verified parity rows (COMB-351, STRAT-280, TOWN-019) cite a test file that does not exist. TOWN-019 (P0) also claims more than the code does, and TOWN-029 (P0) is marked verified for a home upgrade deleted in #472.

## Approach
Point COMB-351 and STRAT-280 at the real files. Restate TOWN-019 as ruled by rpg-planner and add a test that a home serves the inn's paid bed and no meal. Mark TOWN-029 unsupported, as ruled. Correct the "Town Buildings" limitations line. No `src/` change.

## Revert Path
Revert the commit: documentation, ledger rows and one test only.

## Implementation Notes
- COMB-351: re-pointed only. The row's text names the proof digest scheme `flat-sha256-v4`; main is now at `flat-sha256-v5` (`src/engine/checkpoint.py:30`), so "v4" is history. Not changed, by rpg-planner-ubuntu's word (2026-12-24).
- STRAT-280: `test_need_pull.py` proves the pull curve, the arrival level and the kind's own rate, not REST_IN_PLACE or the present-threat clause. `tests/unit/engine/test_rest_in_place.py` and `tests/unit/ai/test_starvation_is_a_present_threat_weighed_in_goal_selection.py` cover those, and were added to the same line by rpg-planner-ubuntu's word (2026-12-24).
- TOWN-019 and TOWN-029: done as ruled. "As you proposed" for v2_evidence is `src/engine/building_services.py (SERVICE_KINDS, service_delta); src/engine/lodging.py (_bed)`. The ruling, word for word (relayed by rpg-planner-ubuntu, 2026-12-24):

```
Ruling from rpg-planner for TCK-20261116-THREE-PARITY-ROWS-CITE-A-TEST-THAT-DOES-NOT-EXIST: TOWN-019 = A with my wording and one added test; TOWN-029 = yes, unsupported. Read on main at d95a7f16c, no test run by me.

TOWN-019, status verified, P0:
- text: "An inn and a home serve the same paid bed (REST); only an inn serves a meal (EAT)."
  Reason: "distinct recovery semantics" is not true. The bed is the same; the meal is the difference.
- v2_evidence: as you proposed.
- test_path: your three nodes plus one new one. test_eat_is_served_by_the_inn_when_a_home_is_nearer_in_reach does not check which building served the meal, so it would still pass if a home sold meals.
  New test, beside it in tests/unit/engine/test_biological_needs.py, two parts: (1) a hungry body that can pay, with only a home in reach, proposes EAT and gets no meal transfer; (2) the same body proposes REST at that home and gets one paid bed with the inn's price, hp and readiness.
  Also add to the existing test: the meal's source_id is the inn's id.
- support_boundary: "Class-hall visits are not covered: no class-hall building service exists (docs/engine/known_limitations.md; training is TOWN-027). Home upgrade was removed in #472. No shipped world places a home building, so the home bed runs only in unit tests."
  Your last clause (hp and readiness not asserted) goes, because the new test asserts them.
If the new test fails on main, stop and tell me; do not change src or the row to fit.

TOWN-029: status unsupported, P0 stays, test_path null. The schema then needs a support_boundary: "The home upgrade action was deleted in #472; src has no upgrade action and no home-maintenance blocker. Only the home_storage container remains." v2_evidence: "No live code implements home upgrade (deleted in #472)." The present "exhaustive checklist audit" text goes.

One more line in the same PR: docs/engine/known_limitations.md 1.2 "Town Buildings" says "Tavern (EAT)", but SERVICE_KINDS says EAT is served by the inn, REST by inn and home, SELL by the shop, REPAIR by the blacksmith. Please correct it.
No divergence entry is needed: no behaviour changes here.
```

Correction from the PR #1270 review (rpg-planner, 2026-12-24): the limitations line no longer says the Blacksmith crafts. Recipe learning and crafting in `src/engine/blacksmith.py` both need `building_tiles` to say "blacksmith", and that map is empty in a compiled world. Checked against TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD, which says the same of the recipe learning and leaves it unwired on purpose, and by compiling `frontier_living_world` at seed 42 (one world): 0 `building_tiles`, with a blacksmith among its buildings.

## Test Summary
All 84 test cases cited by COMB-351, STRAT-280 and TOWN-019 collect and pass; test_biological_needs.py and the three ledger test files pass; the ledger writer's `--check` exits 0. Details below.

Check that every path in a `verified` row's `test_path` is on disk (split on `;`, `,` and whitespace, `::node` stripped, tokens that do not look like a path skipped and counted, so bare test names are not checked). Script:
```python
"""List every path in a `verified` parity row's test_path that is not on disk (split on ; , whitespace; ::node stripped; prose tokens skipped and counted)."""
import glob, os, re, yaml
rows = cited = paths = skipped = 0; missing = []
for f in sorted(glob.glob('docs/parity_ledger/*.yaml')):
    d = yaml.safe_load(open(f))
    assert isinstance(d, list), f
    for r in d:
        if r.get('status') != 'verified': continue
        rows += 1
        if not r.get('test_path'): continue
        cited += 1
        for p in re.split(r'[;,\s]+', r['test_path']):
            q = p.strip('`()').split('::')[0]
            if not ('/' in q and re.search(r'(\.(py|tsx?|jsx?)|/)$', q)): skipped += bool(q); continue
            paths += 1
            if not os.path.exists(q): missing.append((f, r['id'], r.get('priority'), p))
for m in missing: print(*m)
print(f'verified rows {rows}; with a test_path {cited}; paths checked {paths}; non-path tokens skipped {skipped}; missing {len(missing)} in {len({m[1] for m in missing})} rows')
```
Output on the final ledger:
```
docs/parity_ledger/infrastructure.yaml INFRA-280 P2 term/
docs/parity_ledger/infrastructure.yaml INFRA-280 P2 test/StatsView.test.tsx
docs/parity_ledger/infrastructure.yaml INFRA-280 P2 dist/assets/index-BTY5NTAg.js
docs/parity_ledger/strategic_cognition.yaml STRAT-271 P1 tests/unit/world/test_reproduction_humanoid_cadence.py::test_humanoid_offspring_home_region_id_set_from_spawn_position
docs/parity_ledger/strategic_cognition.yaml STRAT-271 P1 tests/unit/world/test_reproduction_humanoid_cadence.py::test_humanoid_offspring_home_region_id_none_when_no_region_resolved
docs/parity_ledger/world_dynamics.yaml WORLD-120 P2 tests/unit/world/test_natural_creature_reproduction.py::test_camp_maturity_threshold_spawns_natural_creature_offspring
docs/parity_ledger/world_dynamics.yaml WORLD-120 P2 tests/unit/world/test_natural_creature_reproduction.py::test_natural_creature_birth_nudges_young_cohort_by_one
verified rows 2017; with a test_path 813; paths checked 1613; non-path tokens skipped 172; missing 7 in 3 rows
```
- STRAT-271 and WORLD-120: their files were deleted in #1019 (6331ff211). Both are in TCK-20261222-DOCS-AND-PARITY-STILL-DESCRIBE-THE-RETIRED-HUMANOID-REPRODUCTION-PATH-AS-LIVE.
Known gap: STRAT-271 (P1) and WORLD-120 (P2) are still `verified` and still cite deleted test files, until that ticket is done.
- INFRA-280: false hits. Its `test_path` is prose; `test/StatsView.test.tsx` is short for `dashboard-frontend/src/test/StatsView.test.tsx`, which exists, and the other two hits are fragments of the prose. No ticket.
- Ledger writer `--check --base origin/main` on the three edited ledger files: exit 0.
- Capped runs, one at a time: test_biological_needs.py 27 passed, 2 skipped; test_parity_ledger_schema.py 7 passed; test_parity_ledger_check.py 5 passed; test_parity_ledger_schema_gate.py 33 passed.
- Every node cited by COMB-351, STRAT-280 and TOWN-019 collects and passes: 84 passed.
  ```
        7 tests/unit/ai/test_starvation_is_a_present_threat_weighed_in_goal_selection.py
        2 tests/unit/engine/test_biological_needs.py
        9 tests/unit/engine/test_need_pull.py
       26 tests/unit/engine/test_rest_in_place.py
       21 tests/unit/tactical/test_flight_weighs_free_swing.py
        1 tests/unit/world/test_building_interaction_contract.py
       18 tests/unit/world/test_building_services_land_with_their_action.py
  ```
- The new test can fail: with `"home"` added to `EAT` in `SERVICE_KINDS` (local edit, reverted, never committed):
  ```
  >       assert meal.source_id == inn.id  # the inn served it, not the nearer home (TOWN-019)
  E       AssertionError: assert 2 == 1
  >       assert not served("home", "EAT")
  E       AssertionError: assert not [ResourceTransferIntent(source_id=2, source_kind='TOWN_SERVICE', ...
  2 failed (the two tests above, as intended), 25 passed, 2 skipped
  ```

## Files Changed
- docs/parity_ledger/combat_movement.yaml, strategic_cognition.yaml, town_resource.yaml
- docs/engine/known_limitations.md
- tests/unit/engine/test_biological_needs.py
- agent-working/tickets/: this ticket, the duplicate, and one Scope line in TCK-20261222-DOCS-AND-PARITY-STILL-DESCRIBE-THE-RETIRED-HUMANOID-REPRODUCTION-PATH-AS-LIVE

## Completion Summary
COMB-351 and STRAT-280 cite tests that exist. TOWN-019 says what the code does (same paid bed at an inn and a home, a meal only at an inn) and a new test proves the home half. TOWN-029 is unsupported. STRAT-271 and WORLD-120 still cite deleted test files and wait in the TCK-20261222 ticket.
