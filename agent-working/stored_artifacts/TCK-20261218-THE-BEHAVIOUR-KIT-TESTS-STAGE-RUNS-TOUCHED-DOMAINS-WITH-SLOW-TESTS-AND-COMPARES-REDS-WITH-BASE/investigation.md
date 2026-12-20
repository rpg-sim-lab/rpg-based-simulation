---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE
artifact_type: investigation
phase: done
date: 2026-12-20
tags: [testing]
---

# investigation for TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE

## Evidence (inspected tier: source read at origin/main debcc1822; q94's tests section read on the measurement disk; nothing run)
- `route_scope.py` maps 5 domains (`DOMAIN_TEST_DIRS`: movement, combat, progression, economy, quests_guild) through `impact_report.owners_of`, falls back to a `tests/unit/<pkg>` mirror, and drops fully slow-marked files by design (`file_is_fully_slow_marked`, `NOT_SLOW`). It is built for a seat's route (r1-r3), not for "every test dir of a touched domain, @slow included".
- q94's tests section (r2_kit_v1.sh, section 3), the hand list the stage replaces: the two new test files apart; one pytest per touched domain dir with `-m "not extra_slow" --resource-budget large -n 2` (DOMS = tests/unit/engine, content, core, combat, observability, tests/mechanic_scenarios, tests/integration, one tests/tools file); every test file naming a changed module (`grep -rlE NAMES tests`, minus the dirs already covered); docs pins; tests/architecture minus one heavy file, then that file alone; a slow-collect (`-m "slow and not extra_slow" --collect-only`) for the PR body list; basetemp under the run dir, deleted after the `.out` files.
- q94's `complete()` is the collected-vs-ran rule: selected N from "collected N items / M deselected / K selected" or the xdist "N workers [K items]" line, accounted = the sum of failed, passed, skipped, xfailed, xpassed, error counts on the last `=== ... in Ns` line, and a line starting `INTERNALERROR>` is a failure; exit 17 when not complete.
- q94's red handling: red ids come from `FAILED|ERROR tests/...::...` lines (the `-rfE` summary and the xdist `[gwN]` form), sorted unique; each is rerun alone on head and, when its file exists in the base tree, on base; head red and base green is a regression, base red is pre-existing, no file at base is a new test; capped at 40 reruns.
- #1158 (base f5eabfcb3, head 20318ae1e) changes src/systems/world_systems/generator.py, src/worldbuilding/camp_food.py, two data files, docs, and two tests (tests/unit/world/test_spawned_entity_validity.py, tests/unit/worldbuilding/test_camp_has_wild_food_in_range.py). The AC3 comparison uses that change; q94's hand list for #1158's change does not exist on disk (q94 ran on food-taboos-r2, a different change), so AC3 compares with the hand list of the kit that DID run for #1158 if one exists, else with what q94's rules would have chosen for the same change. To settle with testing-planner (Question 2).
- src top-level packages (35): actions ai api certification cli cognition config content content_semantics core domains economy engine entities lab logging observability perf platform progression quests rendering replay runtime scenarios simulation_quality strategy systems testing town views world worldassembly worldbuilding worldgeneration worldmodules. Test trees: tests/unit has the mirror names (plus combat, movement, kernel, quest, resource, social, strategic, tactical, entity, motivation, lab_agent, tools, docs), tests/integration has its own set, plus tests/api, tests/cli, tests/logging, tests/observability, tests/perf, tests/certification, tests/scenarios, tests/simulation_quality at top level. Several packages have no tests/unit mirror under the same name.
- The cli already takes `--config`, so a config with `stages: [tests]` runs the tests stage alone (no new flag needed). The stage list is read from the config and each stage is looked up in `stages.registry()`.

## AC3 result (selector run on #1170: base 02b2c93e7^1, head ac3431867)

Selector run in-process on the real diff (32 changed files) and the head tree; targets expanded to test files and compared with q94's hand list (r2_kit_v1.sh `DOMS` plus its NAMES grep result, `named_module_tests.txt`): q94 806 files, selector 750, 190 files in q94 not in the selector. Not a superset; each difference:

- 141 files under `tests/unit/observability`: q94 chose that directory by hand (an event-shaped consumer of the engine change). `src/observability` is not touched, so the domain map does not pick it; `observability` is kernel-reached only for its own changes. Judgement the selector cannot make from file names. Reported, not added.
- 1 file `tests/tools/test_wolf_starve_kit.py`: hand-chosen kit test for the same reason.
- 48 files from q94's concept-token grep (`appraisal|hostility|...|FactionDefinition|get_faction`): q94's regex is an unanchored substring over class and function names; the selector names a module by dotted path, path or non-generic file stem as a whole word. 14 match only `appraisal` as a substring, 7 only a faction class or function name, 26 were in q94's list without matching the printed regex (hand additions).
- The selector adds `tests/engine`, `tests/unit/kernel`, `tests/unit/movement`, `tests/unit/tactical` (engine domain), `tests/integration/content`, `tests/architecture`, and the whole-word name matches (about 60 files, 40 of them for `appraisal`, 45 for `known_places`).
- Over-selection control: the bare stem `schema` of `src/content/schema.py` first selected 70+ unrelated files; `tests.generic_stems` now drops generic stems, the dotted path still names the module.

Decision recorded for the PR: the gap is known judgement (observability, wolf_starve kit) and substring grep; the rpg-planner can add `observability` to `tests.kernel_reached`-style rules or the always list as a data edit.
