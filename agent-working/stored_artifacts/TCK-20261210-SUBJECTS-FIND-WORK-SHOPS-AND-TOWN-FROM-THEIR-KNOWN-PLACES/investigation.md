---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES
phase: done
artifact_type: investigation
tags: []
---

# Investigation (written 2026-12-10 before code; S2b-i)

Base origin/main 771d0c525. Inspected = read at the line; traced = callers by grep; nothing executed.

- Finders today read the true map: work_shift.py:132 `nearest_work` (all buildings, true purse via `_can_pay_shift`, `serves`), shop_sale.py:68 `nearest_sale` (all shops, `plan_sale` against the shop's true purse); callers opening_steps.py `shop_sale_in_reach`, `work_in_reach`, `_earn_then_buy_step`, `_search_blocker`, `_seek_work_step` (target `state.town_center`).
- S2a already moved `nearest_inn` (work_shift.py:50) to known places and added the SEARCH step with rule 0 (`_nearest_known_settlement_place`, known building in a settlement region) after SEEK_WORK in the ordered step list.
- `PlaceSign` has no purse, pay or refusal (cognition.py:289-300); `KnownPlace` has `last_seen_tick` only. Perception settings home: data/content/perception/perception_settings.yaml (`search_cell_forget_ticks: 2400`, `search_look_wait_cells: 3`).
- The three open reads (traced): need_paths.py's only importer is tools/need_path_report.py (offline); `FlowFieldService` has no src caller (tests only); `TownNavigation` is called from src/world/providers/requirements.py:152 (the `near_service` precondition, an action-time check, used via action_intent.py), and src/town/shop.py is ShopService from action_intent.py (action time; it takes the first functional shop in dict order).
- No F1 test exists; the one-reader guard (tests/unit/engine/test_perceived_places_have_one_reader.py) only checks `.known_places` access. No F2 spy exists (tools/rpg_measure spies are for other counts; tools/ and tests/ have no F2 by the spec's definition).
- Lane B diff vs cbe8613c4 (git, read-only): src files tactical.py, tactical_rest.py, tactical_flight_guard.py, tactical_reflex.py, core/reflex_id.py, three observability/cognition writers, observability/config.py; docs/registry overlap only with registries/mechanisms.yaml, docs/mechanics/04, docs/parity_ledger/strategic_cognition.yaml, the registry completeness test, docs/REGISTRY.yaml.
- Open reads left: none for S2b-i. The exact (file, function) keys of the F1 allowlist come from one scan, which is the first S9 read.
