---
status: active
layer: compliance
authority: P2
audience: agent
ticket_id: TCK-20261116-THREE-PARITY-ROWS-CITE-A-TEST-THAT-DOES-NOT-EXIST
phase: open
date: 2026-11-16
tags: [documentation]
---

# TCK-20261116-THREE-PARITY-ROWS-CITE-A-TEST-THAT-DOES-NOT-EXIST

## Title
Three verified parity rows (COMB-351, STRAT-280, TOWN-019) cite a test file or node that does not exist on main, so their stated proof points at nothing

## Status
INPROGRESS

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

## Out of Scope
- The list-form schema change (TCK-20261116-PARITY-TEST-PATH-BECOMES-A-LIST, which lands after this).
- Any other row; the 1,210 untested rows (TCK-20261114-PARITY-LEDGER-TEST-PATH-ERRORS-REMAIN-IN-SEVEN-FILES).

## Acceptance Criteria
1. Each of the three rows' test_path entries collects on main: show the `--collect-only` output.
2. The diff touches only those rows' test_path lines, plus TOWN-019's support_boundary if rpg-planner rules it should narrow.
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

## Implementation Notes
- COMB-351: re-pointed only. The row's text names the proof digest scheme `flat-sha256-v4`; main is now at `flat-sha256-v5` (`src/engine/checkpoint.py:30`), so "v4" is history. Not changed, by rpg-planner-ubuntu's word (2026-12-24).
- STRAT-280: `test_need_pull.py` proves the pull curve, the arrival level and the kind's own rate, not REST_IN_PLACE or the present-threat clause. `tests/unit/engine/test_rest_in_place.py` and `tests/unit/ai/test_starvation_is_a_present_threat_weighed_in_goal_selection.py` cover those, and were added to the same line by rpg-planner-ubuntu's word (2026-12-24).
- TOWN-019: waiting for rpg-planner (u24)'s ruling; the row is untouched.

## Test Summary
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
Output before the TOWN-019 edit:
```
docs/parity_ledger/infrastructure.yaml INFRA-280 P2 term/
docs/parity_ledger/infrastructure.yaml INFRA-280 P2 test/StatsView.test.tsx
docs/parity_ledger/infrastructure.yaml INFRA-280 P2 dist/assets/index-BTY5NTAg.js
docs/parity_ledger/strategic_cognition.yaml STRAT-271 P1 tests/unit/world/test_reproduction_humanoid_cadence.py::test_humanoid_offspring_home_region_id_set_from_spawn_position
docs/parity_ledger/strategic_cognition.yaml STRAT-271 P1 tests/unit/world/test_reproduction_humanoid_cadence.py::test_humanoid_offspring_home_region_id_none_when_no_region_resolved
docs/parity_ledger/town_resource.yaml TOWN-019 P0 tests/unit/world/test_recovery_class_hall.py::test_class_hall_inn_rest_recovery
docs/parity_ledger/town_resource.yaml TOWN-019 P0 tests/unit/world/test_recovery_class_hall.py::test_home_upgrade_blocker
docs/parity_ledger/world_dynamics.yaml WORLD-120 P2 tests/unit/world/test_natural_creature_reproduction.py::test_camp_maturity_threshold_spawns_natural_creature_offspring
docs/parity_ledger/world_dynamics.yaml WORLD-120 P2 tests/unit/world/test_natural_creature_reproduction.py::test_natural_creature_birth_nudges_young_cohort_by_one
verified rows 2018; with a test_path 813; paths checked 1612; non-path tokens skipped 172; missing 9 in 4 rows
```
- STRAT-271 and WORLD-120: their files were deleted in #1019 (6331ff211). Both are in TCK-20261222-DOCS-AND-PARITY-STILL-DESCRIBE-THE-RETIRED-HUMANOID-REPRODUCTION-PATH-AS-LIVE.
- INFRA-280: false hits. Its `test_path` is prose; `test/StatsView.test.tsx` is short for `dashboard-frontend/src/test/StatsView.test.tsx`, which exists, and the other two hits are fragments of the prose. No ticket.

## Files Changed

## Completion Summary
