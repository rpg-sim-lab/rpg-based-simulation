---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY
artifact_type: plan
tags: [delivery, process-improvement]
---

# Plan: tools/delivery/route_select.py (report-only router v1)

## Files
- New `tools/delivery/route_select.py` and `tools/delivery/delivery_routes.yaml`.
- Edit `tools/delivery/pr_render.py`, `tools/gate_checks/post_close_check.py`.
- New `tests/tools/test_delivery_route_select.py`, `tests/tools/fixtures/delivery_route_replay.jsonl`.

## 1. Data file
`caps` (r1_src 150, r1_files 5, r3_src 400, reroute_factor 2), `r0_prefixes` (docs/, agent-working/, agent-monitoring/, .claude/handover/), `r3_prefixes` (data/, config/, content/, codebase/baselines/, tests/fixtures/), `r3_files` (src/core/state.py; migration name/dir rule), `r2_prefixes` (src/api/, .github/workflows/), and per route its `phases` and `selector` (none/small/medium/heavy). A bad or missing key raises: no silent default.

## 2. Inputs
`route(root, base, head, run_command)`; base defaults to `git merge-base origin/main HEAD`. `git diff --numstat -M <base>...<head>`, rename resolved to the new path, `changed_files.is_excluded` applied (imported). All file text is read with `git show <rev>:<path>`, never the working tree, so CI and local agree. The result is pure data: route, reasons [(route, trigger, path, detail)], checks, grep patterns, hits, `unknown` entries. A read that fails adds an `unknown` entry naming the trigger; the printed route then says "at least R<n>".

## 3. Triggers (max wins)
As the ticket lists them. src lines = added+deleted under src/; src files = src/**.py; layer = `src/<top>`, `src/domains/<x>` apart, as in the replay.
- **Parity-cited symbol.** `yaml.safe_load` every docs/parity_ledger/*.yaml **at base**. For each `v2_evidence` string, find every `src/..\.py` match; the segment after match i up to match i+1 belongs to path i, so one entry citing several paths gives each path only its own symbols. Symbols = backticked identifiers in the segment, last dotted part, paths dropped (the replay's SYM rule). A path with no symbol is not a trigger. `::sym` citations: see Open question A.
- **Hunk overlap.** `git diff -U0` hunks; AST spans (lineno..end_lineno, decorators included) of every FunctionDef/AsyncFunctionDef/ClassDef by name. New-side hunks against head spans, and old-side hunks against base spans (so a deleted cited function counts; deviation from the replay, Open question C). Deleted cited file = hit. Unparseable file = hit with "unparseable".
- **Mechanisms.** Paths from `implemented_by` at base **and** head, parsed by `tools/mechanism_registry/registry.parse_implemented_by_entry`; read-only.
- **Test weakening.** In tests/**: net removal per file of `assert` statements or `test_*` functions (AST count base vs head, so a moved or edited assert is not a hit), deleted test file, or a new `skip`/`skipif`/`xfail` marker or call. Reading of "a removed assert line": Open question B.
- **New public symbol (R2).** Top-level def/class names not starting `_`, head minus base, in src/**.py; a new file counts all.

## 4. Module-path grep patterns
For each changed .py under src/ or tools/ with module `a.b.c` (`__init__.py` -> `a.b`):
- `\ba\.b\.c\b` (dotted import, `-m`, monkeypatch strings);
- `from a\.b import [^#]*\bc\b` (and the parenthesised multi-line form, matched over file text);
- `a/b/c\.py`.
Never the bare stem. Search `git grep` over tests/ at head; print each pattern with its hits. Known limit: a path built from parts (`root / "tools" / "x.py"`) is not found; printed in the output.

## 5. Anti-quick-fix checks (R1 and up; R0 = not applicable)
Closing ticket = a done/ ticket file new at head vs base; with none, (a) is `not applicable (no closing ticket in the diff)`.
- (a) `## Approach` of every closing ticket has a non-empty `Covers:` line.
- (b) some `test_*` function under tests/ is new or its AST differs from base.
- (c) for those tests: a `parametrize` with at least 2 cases, or at least 2 calls to a changed function with different literal args. "Changed function" = a non-test def overlapping a hunk. No changed Python function -> not applicable. Non-literal argvalues -> `not met (cases not literal)`.
Output ends: "Whether the Covers class is the right generalisation and whether the second input differs in kind is for the reviewer."

## 6. Output and CLI
`python3 tools/delivery/route_select.py [--base REF] [--json] [--expect R<n>]`. Exit 0; 3 only when `--expect` is lighter than computed; 2 for a usage or data-file error.

## 7. Hooks
- **pr_render:** one line after the tickets table inside `## Tickets` (and the ticketless body): `Route: R<n> (script: <first 3 reasons>, +N more)`. No new template section, so the pinned section order, caps and optional list do not change, and the capped sections are untouched. Any failure renders `Route: unknown (<error type>)` and never raises. `--check` will report `## Tickets` as differing on a PR body rendered before this change (report-only).
  Existing tests: test_delivery_pr_render.py, test_delivery_templates.py, test_lifecycle_section.py, test_pr_body_lint.py.
- **post_close_check:** one `Line("PR", "route", "info", ...)` from `ctx` base/head (the merge base is added to Context with a default of None), wrapped so any failure is `unknown (...)`. Never a flag state; exit stays 0. Existing test: test_post_close_check.py (constructs Context by keyword, so a defaulted field changes no call).
- **No existing test expectation is expected to change.** If a run shows one, I stop and report it: that is an owner ask.

## 8. Replay fixture
JSONL, one row per PR: `{"n", "s" src lines, "f" first CI outcome, "p" trimmed paths, "y" parity-symbol paths from the replay}`. Paths: every src/ path, plus one representative per other prefix that a trigger can see; monitoring dropped. Measured: 923 rows, 6070 paths, about 315 KB (45310 paths, 3.3 MB untrimmed). The one-off generator lives on an evidence branch, cited by sha, and asserts that trimmed and untrimmed rows route the same. The test routes rows through the same path/size functions as the live router with the stored parity flag, and pins R0 17.0 / R1 52.3 / R2 11.9 / R3 18.7 ±1.

## 9. Order
Code and tests; ruff and mypy; then, with a HOST GO, the AC6 list. AC2's "measured and reported" shift for mechanisms and test weakening needs a one-off per-PR git read over the 923 squash shas (no src import): its own S9 and HOST GO.

## Scope guards
No edit to impact_report, done_checker, implement-ticket.js, CLAUDE.md, delivery_process.md, mechanisms.yaml or the template's section list. Nothing blocks. This PR itself routes R1 under these triggers (tools/ and tests/ only; the fixture is under tests/tools/fixtures/, not tests/fixtures/).

## Open questions (planner; A may be an owner ask)
- **A. `path::sym` citations.** Recommend v1 follows the replay (backticks only), so the shares the owner chose hold, and states the gap in the ticket. Counting them is a trigger change that raises R3.
- **Mechanisms share.** The ticket includes the trigger; on today's bindings R3 among src PRs would be about 74%, not 56%. Recommend building it as written, measuring it properly, and putting the number to the owner before v2. Say if the owner should see the estimate now.
- **B. Test weakening** as a net count per file rather than any removed `assert` line (a line rule flags every edited assert).
- **C. Old-side hunk check** for parity symbols, stricter than the replay.
- **D. Top-level `*.md`** (CLAUDE.md, README): the ticket's R0 list leaves them out, so they route R1. Recommend as written.

## Rulings after review (planner and lead, 2026-12-08; #1045 7506585716)
- A: backticks only. `path::symbol` hits are an `info` reason that never changes the route.
- Mechanisms: built behind `switches.r3_mechanisms`, **default false** in v1; off = `info` reason, on = R3.
- B: net count per test file, plus deleted test file and added skip/xfail; an assert moved to a helper in the same file is no hit.
- Test weakening (lead ruling after the AC2 read): behind `switches.r3_test_weakening`, **default false** in v1; off = `info` reason, on = R3.
- C: old-side hunks too. D: top-level `*.md` routes R1.
- E: the fixture test uses the stored parity flag (said in its docstring). F: the close check runs the PR's own router (§28a), a known gap. G: the router only names the selector route (`r0`..`r3`). H: the fixture generator lives on an evidence branch.
- Measured while building: the migration rule skips R0 paths (a docs file named *migration* is not a migration), which with D moves the replayed shares to R0 16.5 / R1 53.6 / R2 12.9 / R3 17.0.
