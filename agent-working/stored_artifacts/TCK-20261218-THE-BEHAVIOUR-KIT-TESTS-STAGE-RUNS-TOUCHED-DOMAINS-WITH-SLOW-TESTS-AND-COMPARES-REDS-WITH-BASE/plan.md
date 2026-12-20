---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE
artifact_type: plan
phase: done
date: 2026-12-20
tags: [testing]
---

# plan for TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE

## Where the selector lives (the ticket asks the PR to say which, and why)
A kit-local selector, `behaviour_kit/test_selector.py`. It does not extend `route_scope.py`: that module serves a route (r1-r3 sets R, S, G, I, D, K, F), excludes slow by design, and maps 5 domains; an `--include-slow` mode would change what its other callers and tests pin. The kit selector reads the domain map from the kit config (a reviewed data edit, like the cell matrix) and reuses `route_scope.path_name_patterns`-style naming only where it fits: the named-module rule is its own small grep (dotted path and file stem of each changed `src/` or `tools/` module), because route_scope's patterns are shaped for R/S sets.

## Config
`default.yaml` gains a `tests:` mapping (config.py validates it, unknown keys refused):
- `domains`: every `src/` top-level package -> a list of test dirs (may be empty only with a `no_tests` reason string). A unit test checks that every package under `src/` is a key and every listed dir exists.
- `always`: tests/mechanic_scenarios, tests/architecture.
- `marker`: `not extra_slow` (the one marker expression; @slow runs).
- `workers`: pytest `-n` value, default 1 (the standing host rule); q94 used 2 (Question 3).
- `heavy_alone`: files run apart from their directory (q94: the unwired-subject check), so a heavy file does not sit in a parallel group.
- `red_rerun_cap`: 40, as q94.

## The stage (`behaviour_kit/tests_stage.py`)
1. Select: `git diff --name-only base head` -> (a) test files changed in the diff, (b) test dirs of each touched src package from `domains`, (c) `always`, (d) every test file that names a changed module. Packages with no mapped dir are reported as "no test dir covers X" in the report (never silent).
2. Run on the head tree only, strictly serial, one pytest command per group, `-p no:cacheprovider -v --no-header -o addopts= -rfE --basetemp=<work-root>/pytest_basetemp`, each into its own `.out`, busy_gate before every command (the existing `Context.gate`).
3. Completeness per `.out` (q94's `complete()` as a parser, tested on fixtures cut from q94 outputs): a shortfall, a missing summary or INTERNALERROR is a STOP.
4. Reds: ids from status tokens only (`FAILED`/`ERROR` followed by `tests/` ... `::`), unique. Each id is rerun alone on head and on base (when its file exists there). Head red + base green = FINDING; red on both = "pre-existing"; no file at base = "new test, red". Beyond the cap the remaining ids are listed as unclassified and the stage is a STOP.
5. Slow list: a `--collect-only -m "slow and not extra_slow"` over the same targets; the report carries a "Slow tests that ran" block ready for the PR body.
6. Cleanup: basetemps removed after the `.out` files exist, listed in the report (existing cleanup.py).
7. Registered in `stages.registry()` as the real `tests` stage; run alone with a config of `stages: [tests]` through `--config` (already supported). Note: under the seat-comms plan a kit over 60 min runs one queue job per stage, and a stage over 60 min splits by directory root: `tests.roots` (optional, a subset of the selected dirs) lets one job run part of the selection. Lock passing between stages is a later ticket and is not built.

## Ride-alongs
- README.md under `tools/test_architecture/behaviour_kit/`: what the kit is, the exit codes, a queue run (host_ask, the qid snippet `qid=$(basename "$(dirname "$(readlink -f "$0")")"); [[ $qid =~ ^q[0-9]+$ ]] || qid=unknown` passed as `BEHAVIOUR_KIT_HOST_SLOT_ID="queue $qid"`, host_wait, reading `.rc` files), and the stage list.
- The report heading "Helper shas" says they are read from the kitted head, not from the running kit.

## Order
1. config + selector + tests (AC1). 2. completeness and red parsers + fixtures (AC2). 3. the stage, with fake process tests like the static stage's. 4. README and heading. 5. AC3 comparison on #1158's change. 6. CI by dispatch (no local pytest). 7. Kit file and host_ask for AC4 (testing-planner reads the kit; rpg-planner approves the job).

## Rulings (testing-planner, review APPROVED_WITH_NOTES, 2026-12-20)
- Q1: kit-local selector with the domain map in the config. PR body reason: route_scope excludes slow by design, and an --include-slow mode would change what its other callers pin.
- Q2: the ticket's "#1158" was a filing slip. q94 was the hand kit for food-taboos-r2, which is PR #1170 (branch rpg-m1-item6-r2-eats-own-kind, head ac3431867, merged 02b2c93e7). AC3 runs on #1170: base = 02b2c93e7^1, head = ac3431867, against q94's DOMS plus its grep list. No list is reconstructed for #1158 (it is item 6 R1 and has no hand kit). The ticket's AC3 text is fixed and cites this ruling.
- Q3: `-n` default 1; rpg-planner may raise it per run through the config; the report prints the value used.
- Q4: classify the first 40 red ids, list the rest as unclassified, and set the stage verdict to STOP; the full report is still written.
- Note a (BLOCKING for AC1): the report lists every selected target with its reason (changed test, domain of <pkg>, always, names <module>), sorted, so the selection is deterministic and AC3 can be diffed line by line.
- Note b: the named-module grep prints a per-reason count so over-selection by short or common stems (config, utils, models) is visible; a stem matches as a whole word only.
- Note c: the base rerun uses ticket 1's base worktree; busy_gate runs before each rerun too (up to 80 commands at the cap).
- Note e: AC4 needs rpg-planner's HOST GO; the kit file goes to testing-planner first (Order step 7).
