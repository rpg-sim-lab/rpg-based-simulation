---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT

## Title
Mocked tools tests wait an hour in the host queue: run tests/tools files that import no src outside the queue

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 5; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Filed by agent-working-planner-u24.

## Scope
A static import scan (ast, no execution) that lists tests/tools files whose import closure never reaches src/ or a heavy module; a runner that executes only that list outside the host queue with a CPU/time cap; everything else stays queued. OWNER ITEM (D5 host policy): the allowlist rule is approved once by the owner; testing-planner validates the scan and list at the interface.

Scope addendum 2026-12-23 (testing-planner's rule, sent to agent-working-implementer-u24-2):
- tests/conftest.py only: the scan counts imports that run when the file loads and skips function bodies. Every other conftest, test file and imported module stays strict.
- The root conftest has an autouse fixture whose body imports src, so the runner turns on a runtime block: any attempt to import src fails the session.
- Python started through a variable (example: tests/tools/test_build_index.py) is not seen by the scan today; only a short named list of programs passes.
- This ticket now also changes tests/conftest.py. rpg-planner reviews that part before the PR.
- testing-planner's count on main's tree: 0 of 388 files as built, about 234 with this rule. testing-planner checks the finished scan and its list before first use.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. The scan is static only (ast, -B, no writes). 2. A file importing src transitively is never on the list (test with a planted transitive import). 3. q132-shaped kits run in under a minute without a queue slot. 4. busy_gate is respected (no run while a measurement is active, if testing requires it). 5. In a run by the runner, an import of src from a fixture or a hook fails the session (test with a planted fixture import). 6. A src import inside a function body is skipped in tests/conftest.py only; the same import in another conftest keeps its files off the list. 7. A file that starts Python through a variable is off the list. 8. rpg-planner's review of the tests/conftest.py change is recorded before the PR.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/host_queue/, tools/gate_checks/, tests/tools/, tests/conftest.py

## Assumptions / Open Questions
Whether runs must still pause during active measurement is testing-planner's/rpg-planner's call.

## Durable state, lifecycle and clocks
None: the list is computed per run.

## Problem
Host rule: every pytest goes through the queue; on 12-20 a <1 min mocked test (q132) waited behind a 1h job.

## Approach
Allowlist by static import closure; queue keeps everything that touches src.

## Revert Path
Revert this ticket's PR. The frozen C4 baseline (892c9a07f) is never rewritten.

## Implementation Notes
Interface note (for testing-planner validation before first use):
- Scan: `python3 -B -m tools.sessions.preflight_scan [--summary] [--root R] [--test-dir D]` prints JSON to stdout, writes nothing, executes and imports nothing from the repo (ast only; about 1.4 s, 30 MB on the real tree). Class `RepoScan` in tools/sessions/preflight_scan.py.
- Method: for each tests/tools/test_*.py, breadth-first import closure over repo modules (absolute and relative imports; `from a import b` also tries submodule a.b; every parent package `__init__.py` is part of the closure; cycles handled). Roots are the test file plus every conftest.py from its directory up to the repo root. Imports are not followed into `src` or the heavy list (numpy, pandas, scipy, torch, ...): reaching either excludes the file. Imports inside functions or TYPE_CHECKING blocks count (conservative). Unresolvable non-repo names are treated as stdlib/third-party and allowed unless heavy.
- Unknowns that DISQUALIFY (in the test, any closure module, or a conftest): importlib.import_module, __import__, runpy.run_module/run_path, pytest.importorskip, `pytest_plugins =`, subprocess run/Popen/call/check_* whose arguments mention sys.executable, "python*", "-m", "-c" or a .py path, and unparseable source. No plugin is named in pyproject (no addopts/-p).
- List location: not stored; computed per run. JSON keys `allowlisted` (sorted paths), `excluded` (sorted; per file `reasons` as sorted strings with the shortest import chain `a.py -> b.py -> import src.x`, and `own_closure_clean`), `counts`.
- Runner: `python3 -B -m tools.sessions.preflight_run [--dry-run] [--timeout S] [--python PY]`. Refuses (rc 2) when the list is empty, or when busy_gate (`rpg_busy` from busy_gate_with_light_jobs.sh with LIGHT_OK=0, so any rpg pytest/measurement counts) reports a heavy job. Otherwise `timeout S nice -n 19 env PY=.. rpg_light.sh <root> -q <files>`: rpg_light.sh gives the 1G MemoryMax/no-swap scope and its own light-lock and memory-floor refusals. Nothing in hooks, docs or kits uses it yet.
- Real-tree result (357 test files in tests/tools): 0 allowlisted, 357 excluded. EVERY file is excluded because tests/conftest.py imports src (src.core.items, src.core.registries) at module level, and pytest loads it for any test under tests/. 242 files are excluded only for that reason (own closure clean; tests/tools/conftest.py is clean). Other reasons among the 115: reaches src 17, subprocess launching python 94 (run 90, Popen 4), dynamic imports 14 (__import__ 7, import_module 4, importorskip 2, run_path 1), heavy numpy 2 (a file can have several).
- Consequence: the list stays empty (so AC3, q132-shaped kits outside the queue, is NOT met on today's tree) until the run can skip tests/conftest.py. rpg_light.sh refuses --noconftest/--confcutdir/-c/--rootdir, and I did not edit lib files or the conftest. Decision for owner/testing-planner: either (a) allow `--noconftest` plus a tools-local conftest in the light launcher, or (b) split the src-importing fixtures out of tests/conftest.py into tests/ subdirs that need them. Until then the runner refuses with "allowlist is empty".

### testing-planner ruling on the scan (2026-12-23; approves the rule, not the code)
State at 508a4243c: 0 of 389 files listed (257 excluded only by the root conftest). testing-planner's count with points 1 and 4: 234 of 388 (git only; du, df, tar, sleep add a few).
1. Only `tests/conftest.py` gets the import-time rule: count imports run at load (module level incl. `if`, `try`, class bodies), skip function bodies; `run_module`/`run_path` count only if `runpy` is imported.
2. Everything else stays strict (other conftests, test files, everything they import). A src import in any function of another conftest excludes all files under it. No fixture-by-name search.
3. Runtime block: the runner sets an env var (e.g. `RPG_BLOCK_SRC_IMPORT=1`; env because rpg_light.sh refuses `-p`). When set, the root conftest installs a finder refusing `src` and `src.*`, records each attempt, and the session ends non-zero on any attempt even if caught, naming module and test. `src` already loaded at conftest load fails at once.
4. A subprocess call passes only if its first element is a literal from a named list (git, du, df, tar, sleep). A variable, bash, make, node or anything else excludes; so do os.system, os.popen, os.exec*, asyncio subprocesses, multiprocessing. (tests/tools/test_build_index.py builds its command from `make -n` and would otherwise be listed.)
Tests to add: root exception applies to tests/conftest.py only (same lazy import in tests/tools/conftest.py excludes); module-level src import in the root conftest still excludes all; command held in a variable excludes; with the block on, a test importing src in its body, one catching the ImportError and one getting src via a fixture each fail the session, a src-free test passes; with the variable unset the existing lazy-src tests stay green.
Before first use: preflight_run must set RPG_LIGHT_CACHE_DIR (rpg_light.sh refuses without it); measure time and peak memory of the first full run (120 s is unmeasured; a timeout is a failure, drop no files); point 3 edits tests/conftest.py, so rpg-planner reviews that part before the PR. Send testing-planner the new scan output and the diff; it checks scan and list before any use.

### Built 2026-12-23 (ruling points 1 to 4; replaces the list counts above)
The four points and the listed tests are implemented. preflight_run sets RPG_BLOCK_SRC_IMPORT=1 and RPG_LIGHT_CACHE_DIR.
Three gaps the scan itself had, each of which listed files it should not have, are closed (stricter than the ruling, for testing-planner to check):
a bare name imported after a sys.path insert (tools/, tests/, codebase/) is now followed; a package directory without __init__.py no longer stops the walk; spec_from_file_location disqualifies. concurrent.futures.ProcessPoolExecutor and pty count as process launches; a launcher passed as a value disqualifies, a type annotation does not.
Result on this tree: 149 listed, 240 excluded of 389 (testing-planner's estimate was 234 listed). The scan now takes about 10 s (was 1.4 s).

### Evidence and notes for the PR
- Owner approval for running these files outside the queue: #1093 7884061139 item 2 (2026-12-20, WS6A host policy).
- AC3: three files by name, 16.5 s wall (about 10 s of it the scan), 75 passed, 21281951e. AC5 to AC7: tests in test_preflight_scan.py. AC8: met by testing-planner's review in place of rpg-planner's (see below).
- Full list: anon peak 855 MiB of 1 GiB, two short spikes late in the run, oom_kill 0; a killed full run means a heavy test, not a reason to raise the cap (testing-planner 12-23).
- The spikes are in the last ten files of the list: a measured run of those ten alone reached anon 798 MiB; the other five groups of ten before them stayed under 200 MiB. Not narrowed further.

### Review of the tests/conftest.py change (AC8, 2026-12-23)
rpg-planner had not reviewed it (waiting for its /clear) and suggested that testing-planner, whose ruling point 3 set the condition, accept its own review, given two checks. testing-planner accepted. For the PR body: "tests/conftest.py reviewed by testing-planner in place of rpg-planner, who had no objection given checks (a) and (b); both hold at 74837d6b4." (a) With RPG_BLOCK_SRC_IMPORT unset, normal runs are unchanged. (b) Nothing in CI or the RPG kits sets it (testing-planner searched local and fetched branches since 12-19, evidence/* included, and the shared kit scripts). testing-planner read the diff and ran no tests; a further change to that file goes to it first.

## Test Summary
12-23, after the ruled rules: 76 passed via the live rpg_light.sh (test_preflight_scan.py, test_root_conftest_lazy_src.py, test_conftest_resource_budget.py). ruff clean on the two tools files and the test; code-health ratchet rc=0 on the 4 files; mypy clean on the 2 tools files. 
Git-started programs (testing-planner's check, 12-23): a file naming a git hook or a setting that makes git run a program is excluded; the bare word "update" passes, `hooks/update` does not. 149 to 148, removing only test_post_commit_reindex_opt_in.py.
First full run at 3cbbe0f7a (preflight_run, block on): rc=0, 2292 collected = 2275 passed + 17 skipped, 0 failed, no BLOCKED src import. Wall 112 s against the 120 s timeout; pytest's own 95 s. Peak memory 1073741824 bytes, which is the scope's MemoryMax (the cgroup figure counts page cache; no OOM). The 8 s margin and the reached cap were raised with testing-planner.
testing-planner accepted the scan and list (148) and asked for named files and two timeouts, built at 21281951e: preflight_run takes test file names (one unlisted name refuses the whole call), 120 s named, 240 s full.
Measured at 21281951e. Three files by name: rc=0, 75 passed, 16.5 s wall (about 10 s of it the scan), anon peak 40 MB: AC3 is met for named files. Full list: rc=0, 2275 passed + 17 skipped, 104 s wall, anon peak 896081920 bytes (855 MiB of the 1 GiB cap), memory.events max=2171, oom_kill=0. anon is close enough to the cap (no swap) that testing-planner decides.

After merging main 2fc58d304 (merge 6473fcac8, 12-23): the same three test files, 90 passed via rpg_light.sh.

## Files Changed
- tests/conftest.py (src block behind RPG_BLOCK_SRC_IMPORT)
- tools/sessions/preflight_scan.py (new)
- tools/sessions/preflight_run.py (new)
- tests/tools/test_preflight_scan.py (new)
- agent-working/tickets/inprogress/TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT.md
- docs/guides/delivery_process.md (Short path: the preflight runner)

## Completion Summary
Built the static import scan and the capped runner: named tests/tools files that reach no src run outside the host queue, with a runtime block on src imports. 148 files are listed at 3cbbe0f7a's scan and testing-planner accepted the list. AC8 was met by testing-planner's review instead of rpg-planner's.
