---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES
artifact_type: test_plan
tags: []
---

# Test plan

Instrument: evidence/item_table_census_plugin.py, loaded with `-p`; it edits no file. Four tables: base (today), values (content value only), shared (content value and weight, legacy ids kept), content (what the game has). For each test it writes the outcome and the differing item ids that were looked up. Its four tables were checked by import only [executed]; it has not yet run under pytest.

Every run below waits for the planner's word, one at a time, under the usual 3 GB scope with --basetemp on /data.

## Before code
| run | tests | table | answers |
|---|---|---|---|
| 0 smoke | tests/unit/core/test_root_conftest_registry_isolation.py, tests/unit/resource/test_domain_8_economy.py | content | the plugin works under pytest |
| 1 census | the files of evidence/tests_that_can_reach_the_item_table.txt, one directory at a time as CI does, `-m "not slow and not extra_slow"` | content | every red, and every green test that reads a differing item |
| 2 attribution | only the reds of run 1 | base, values, shared | red already today, or caused by value, by weight, or by a missing legacy id |
| 3 slow | slow in-process engine tests outside tests/perf that are not corpus guards, test_behavioral_5k.py included | content, then base on the reds | the slow reds |

The corpus guards need no census run: their pins and the kit's k0 cells are already content-value runs.

## After code
1. New: the item table tests run on equals a table built fresh from data/content, item by item and field by field. Shown failing on today's conftest first.
2. New: `src/core/items.py` holds no item values of its own (only if plan step 3 is accepted).
3. Acceptance: urban_political 42 1000t and unit_selfmodel_pilot 42 1000t, per-tick state hashes, pytest guard against command line at one commit.
4. If `src/core/items.py` changes: per-tick state hashes, base against head, on command-line runs (those two worlds and one with crafting and shops, frontier_marches 42 200t). Equal on every tick.
5. Every test changed, its whole directory, the registry and content directories, tests/tools/test_root_conftest_lazy_src.py; then the slow tests of each touched domain.
6. Import contracts, code-health, frontmatter.
