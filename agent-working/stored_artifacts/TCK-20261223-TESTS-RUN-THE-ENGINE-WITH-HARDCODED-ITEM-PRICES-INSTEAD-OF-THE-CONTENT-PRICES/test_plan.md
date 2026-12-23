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

No host run without the planner's word (8d has the host). Until then the checks run on GitHub.

## A. Without the host
1. Compile, ruff, import contracts, code-health, frontmatter.
2. A dispatched test.yml run on the branch. The red list is its reds minus the reds of main's run at the same base; the job lists are compared, and a job that did not run is reported.

## B. New test
The item table inside a test equals the game's: same ids, every field. The reference comes from a fresh subprocess that imports what a command-line run imports. Shown failing on the old conftest.

## C. On the host, on the planner's word
Instrument: evidence/item_table_census_plugin.py, loaded with `-p`; it edits no file. Its tables: base (the old test table), values (content value only), shared (content value and weight, legacy ids kept), content (what the game has). For each test it writes the outcome and the differing item ids that were looked up. Its four modes describe the OLD conftest, so runs 1 to 3 use a tree with the old tests/conftest.py. Usual 3 GB scope, --basetemp on /data, one run at a time.

| run | tests | table | answers |
|---|---|---|---|
| 1 census | the files of evidence/tests_that_can_reach_the_item_table.txt, one directory at a time, `-m "not slow and not extra_slow"` | content | every red, and every green test that reads a differing item. 9 of 79 directories done |
| 2 attribution | only the reds | base, values, shared | red already on base, or caused by value, by weight or by a missing legacy id |
| 3 slow | slow in-process engine tests outside tests/perf that are not corpus guards, test_behavioral_5k.py included | content, then base on the reds | the slow reds |

tests/integration/observability ended rc 4 in run 1 (its own conftest imports src before the plugin could wrap the snapshot). The plugin was changed after that; the directory is run again and is not counted until then.

Then:
1. tests/unit/core/test_root_conftest_registry_isolation.py WITHOUT workers (`-p no:xdist`), and that run is the one cited. Under workers 3 or 4 of its 9 tests skip, so a green parallel run does not prove that the registries are restored between tests. The same limit holds for the census rows of that file.
2. All of tests/unit/worldassembly/test_corpus_diversity.py, not only the two worlds. urban_political 42 1000t SOCIAL is reported as a number: its known-red entry (#1251) hides a failure. The entry stays.
3. Acceptance: urban_political 42 1000t and unit_selfmodel_pilot 42 1000t, per-tick state hashes, pytest guard against command line at one commit.
4. Every test changed, its whole directory, the registry and content directories, tests/tools/test_root_conftest_lazy_src.py; then the slow tests of each touched domain.

## The xpass in tests/mechanic_scenarios
Run 1 reported one. It is test_hunting_kill_to_meat.py `test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at`, the only non-strict xfail of the directory (timing-dependent, owner decision #1093 7696934760; a strict one would have failed). It looks up herb, iron_ore and stone, so the new table can matter. It is there on base: main's run 51286769522 (48bf049e7, old table) also reports 1 xpassed and 2 xfailed in the lane that runs this directory. So the new table did not cause it.
