---
status: active
layer: testing
authority: P2
audience: agent
tags: []
---

# tools/rpg_measure

Tools for the paired-arm and own-job measurements the RPG track runs on frozen trees: `paired.py` (paired arms), `arm_child.py` (one arm, one run), `env_digest.py`
(the installed-distributions digest of the running interpreter), `stats.py`, and `kit_preflight.py` (below), and `simq_nightly.py` (the SimQ nightly comparator: plan, run, compare, report, baseline, post, confirm; see `docs/simulation_quality/audit_workflow.md` section 6).

## Where a measurement stage runs (TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS)

A stage runs either on the development host or on GitHub Actions (`.github/workflows/rpg-stage.yml`, manual dispatch, one job per cell). **A stage never mixes host and
CI cells, and its stage header names where it runs** (`host`, or `GitHub Actions run <id>`). Cells of the two places are compared only to calibrate the route: the same cell run on
both must give the same `final_hash`, with the Python patch version and the `uv.lock` hash recorded for both; a mismatch stops the route and is reported.
The calibration also compares the full Python build string (`sys.version`, in each cell's `identity.json`). `env_digest` differs from the host by design (the runner syncs
with `--no-group lint`), so that difference is not a mismatch. Open risk: an arm tree from before the `lint` dependency group may reject `--no-group lint`; the first
calibration dispatch shows it.

The CI kit is not on main: it lives on the evidence branch `evidence/measurement-stage-ci-kit` (directory `tools/rpg_measure/measurement_stage_ci`) and each dispatch names its commit sha.

## Kit preflight (TCK-20261118-A-DIAGNOSTIC-KIT-PREFLIGHT-CHECKS-EACH-KIT-ON-BOTH-FROZEN-TREES-BEFORE-ITS-RUN)

Every measurement kit (spy, probe, runner, summarizer) is proven on BOTH frozen trees before its S9 run, by a short fixture run, and the table goes in the S9 packet.

```
python tools/rpg_measure/kit_preflight.py <kit>/manifest.json --tree <tree A> --tree <tree B> [--ticks 10] [--python /mnt/data/venv-sync2/bin/python] [--out preflight.md]
```

Exit 0 only when every check passed. The default interpreter is the run's own (`/mnt/data/venv-sync2/bin/python`); the table prints its env digest. The manifest is hand-written JSON
beside the kit (shape in the module docstring): each kit file with its sha256, each process's entry command (placeholders `{python} {tree} {world} {seed} {ticks} {out}
{file:NAME}`), the fixture, the output fields it records, the guard regexes, the hooks it claims, and optional `wraps` (wrapper vs target signatures).

| check | what it catches |
|---|---|
| a | a kit file missing or at another sha than the manifest names |
| b | a script that does not import with the run's interpreter flags, cwd = the tree (with `-I`, a missing `sys.path` fix; `-I` ignores `PYTHONPATH`) |
| c | the 5-10 tick fixture run does not exit 0 |
| d | a recorded field absent, or constant None/default over all entities and ticks (e.g. `navigation.failure_reason`, a field that does not exist), unless declared `may_be_constant` (listed in the table) |
| e | the ok guard line missing, a bad guard line present, ERROR+ log lines, a claimed hook never hit |
| f | a runner or shell file that invokes a `*.py` file that is not a manifest file with a sha (runner v2 calling `blocker_spy.py` while the S9 names v3b) |
| g | a wrapper whose parameters do not match its target's (`ctx` vs `context`, which a swallowed TypeError would hide as "not perceived") |
| h | a heavy kit python file whose name does not match the shared gate's `RPG_HEAVY_WORDS` (`lib/busy_gate.sh`), so other lanes' gates cannot see the job (a `_reader.py` near-miss) |
| i | informational: wall time and the 1-minute loadavg (before -> after) of each fixture run, so later perf reads do not come from file mtimes; always PASS |

### Manifest rules worth knowing

- A hook is `{"name", "count_path"}` or `{"name", "stdout_regex"}`. `count_path` is a dotted path into the output JSON (`a.b`, `[*]` over a list or a dict's values, `[0]` an index); the preflight SUMS the numeric values found (bools ignored) and the hook passes when the sum is at least 1. A path that is absent fails. A list of names (a `hook_coverage` block) is not countable: record a numeric counter in the output if a hook-hit check is wanted.
- Check (b) imports the kit file with the RUN's interpreter flags: the leading flags of the process's `entry` after `{python}`, or an explicit `import_flags` list. An entry with `-I` and no `sys.path` fix fails (b); an entry without `-I` (PYTHONPATH = the tree, as the runs set it) passes. A non-`{python}` entry keeps `-I`.
- Fixture runs use cwd = the tree, so a kit that writes `data/runs` writes into the frozen tree: the S9 `diff -rq` of the trees must exclude `data/runs`, or the preflight must report tree writes.

### The S9 packet line and the evidence labels

The S9 packet carries one line per kit: `Kit preflight: <PASS|FAIL>, manifest sha256 <..>, trees <A sha> <B sha>, interpreter env digest <..>, evidence: executed`, with the preflight table attached.
The preflight run itself is a small diagnostic run on the frozen trees and is recorded under its own S9 line.

Evidence labels, strongest last; a packet states which one each claim has:

- **inspected**: someone read the kit and found no fault (the designer's read). It proves nothing about what runs.
- **executable**: the kit imports and starts on the tree (checks a, b).
- **executed**: the preflight fixture run succeeded with live fields and clean guards on both trees (the whole table PASS). This is what the preflight prints.
- **validated**: the real run's output was checked against an independent source (a known count, a second method, or the unit tests that cover the same writers). A kit is never "validated" by its preflight alone.

### Host-gate hygiene for waiting shells

The shared gate (`lib/busy_gate.sh`) finds a heavy job by `pgrep -af "python.*(<heavy words>)"` plus a project path over the WHOLE command line. A waiting or launcher shell whose command line carries the kit words
(`_spy`, `_probe`, `pytest`, ...) and a project path therefore reads as a heavy job, blocks every other lane's gate and its own (a deadlock). Never self-queue behind the gate, and never put the kit
words on a launcher's command line: put the command in a script file and run that file, as the runners do. Run a heavy job only on the planner's explicit HOST FREE.

## One-off kits and shared tooling

A one-off measurement kit never enters main. It lives on a never-merged `evidence/<ticket-scope>-kit` branch, and the PR body and S9 records cite that branch's commit sha and SUMS. A PR carries only the fix and its regression tests (owner, #715 7207747219).

Shared tooling stays on main: `paired.py`, `arm_child.py`, `env_digest.py`, `stats.py`, `kit_preflight.py`, `replay_digest_*`, `subject_trace_*`, and `person_attack_*` (shared by use: the subject trace and replay digest kits load it).

### Retired kits

These four kits and their tests landed on main before the rule and are removed: `service_refusal_and_need_switch_count` and `inn_refusal_blocker_ownjob` (#1015), and `need_project_cleared_trace` and `escalated_need_switch_ownjob` (#1016). Commit `bd0e3ff5fa181f90c2e87192822b616891759642` on main holds them; get a file back with `git show bd0e3ff5fa181f90c2e87192822b616891759642:<path>`.

## Old names (renamed by owner direction #715 7181423761; no logic change)

The measurement kits and their tests were renamed so a file name says what it measures. The #715 records, the designers' reads and the kit directories under `/mnt/data2/rpg-measure` (sha-pinned evidence, not renamed) use the OLD names.

| old name | new name |
|---|---|
| `tools/rpg_measure/k2k3_count_{launch.sh,logic.py,spy.py,summary.py}` | `tools/rpg_measure/service_refusal_and_need_switch_count_*` |
| `tools/rpg_measure/k2fix_ownjob_{launch.sh,spy.py,summary.py}` | `tools/rpg_measure/inn_refusal_blocker_ownjob_*` |
| `tools/rpg_measure/k3_phase0_{launch.sh,spy.py,summary.py}` | `tools/rpg_measure/need_project_cleared_trace_*` |
| `tools/rpg_measure/k3_switch_{launch.sh,spy.py,summary.py}` | `tools/rpg_measure/escalated_need_switch_ownjob_*` |
| `tests/tools/test_k2k3_count_kit.py` | `tests/tools/test_service_refusal_and_need_switch_count_kit.py` |
| `tests/tools/test_k2fix_ownjob_kit.py` | `tests/tools/test_inn_refusal_blocker_ownjob_kit.py` |
| `tests/tools/test_k3_phase0_kit.py` | `tests/tools/test_need_project_cleared_trace_kit.py` |
| `tests/tools/test_k3_switch_kit.py` | `tests/tools/test_escalated_need_switch_ownjob_kit.py` |
| `tools/release/phase10_enhanced_rollout_gate.py` | `tools/release/rollout_report_gate.py` (class `RolloutGate` unchanged) |
| `tests/certification/test_phase10_enhanced_rollout_gate.py` | `tests/certification/test_rollout_report_gate.py` |

Kit directories on the host (unchanged, old names): `k2k3_kit_v5`/`v6`, `k2fix_ownjob_kit_v1`-`v3`, `k3_phase0_kit_v1`/`v2`, `k3_switch_kit_v1`-`v3`, and their output directories (`k3_phase0_out`, `k3_ownjob_*_out`, `k3_k6_neg_out`, `k2fix_*`). Closed tickets, stored artifacts, monitoring shards and archive docs keep the old names as history. `tests/tools/test_file_names_carry_meaning.py` fails on a new file whose name carries a bare internal code.


## Three-view review of a saved replay (TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY)

Read-only, standard library only (nothing from `src`, so a run needs no S9 for importing the engine). Renders, per chosen body, the travel map, the action timelines, the decision ledger and the goal-switch diagram, plus the run survey.

```
python -m tools.rpg_measure.three_view_review --replay <dir of chunk_NNNN.json> --out <dir> (--bodies 12,20,30 | --auto N)
    [--state <name>.canonical.json.gz] [--decision-trace decision_trace.jsonl] [--label <name>]
```

Writes `three_lives.html`, `ledger_<id>.html` per body and `survey.html`. `--auto N` takes the N busiest bodies (ties: lower id first). The replay holds no regions, buildings, body kinds or end-state needs: pass `--state` for them, otherwise each page lists what it dropped and shows an unknown kind as unknown. Rejected alternatives appear only when a `decision_trace.jsonl` (adventure routes only) is given or sits in the replay dir. Output has no timestamps or absolute paths, so equal input gives equal bytes. `replay_reader.py` (`iter_updates`, `collect_lives`, `body_activity`, `busiest`) is the reusable reader for later metrics tools. Tests: `tests/tools/test_three_view_review.py` on a fixture cut from a real chunk.

## Goal-variety and cognition metrics of a saved replay (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE)

Read-only, standard library only (nothing from `src`). Gives per-run numbers on what bodies are doing. It sets no target or pass line.

```
python -m tools.rpg_measure.cognition_metrics --replay <dir of chunk_NNNN.json> --out <dir> [--state <name>.canonical.json.gz] [--reflex-trace <run dir>/reflex_trace.jsonl] [--label <name>]
```

Writes two files into `--out`: `cognition_metrics.json` (every number) and `cognition_metrics.md` (the same as tables: goal time, class share, projects created by kind vs ever held as current, movement purpose, variety, directives, per body kind, end state). Without `--state`, beliefs, known facts and the within-kind spread show "not available". Exit 2 on an unreadable replay. Equal input gives equal bytes. Tests: `tests/tools/test_cognition_metrics.py`.

**Goal time is the held project.** A body's goal at a tick is the project it holds, with the kind from `projects_add_or_update`. The replay writes every optional update field, so reader rules matter: `current_project_id_set` of `None` (JSON `null`) means **unchanged**, never cleared; `""` means **no project**; any other string takes that project. Ticks before a body's first such write are "(not yet seen)".

**Reflex firings** (`--reflex-trace`, the file a run writes with `OBS_REFLEX_TRACE` on) are counted by reflex id, next to goal variety. Without the option they show "not measured", which is not zero. No share is reported: nothing here counts every action taken.

**Movement purpose is a different measure** and is shown in its own table: the project kind recorded with a body's movement target (`target_purpose_set`). Clearing a target does not clear the project. Do not read this table as goal time.

**Classes** come from `goal_classes.json`, a **draft for rpg-designer review**, not a settled taxonomy. A kind the file does not know is reported as unclassified, never guessed. A follower in a party holds its leader's objective kind as its project kind; those ticks are classed social and also shown on a "party follow" line.

**Scope of a claim.** A report describes only the replay it was made from (one world, seed and length). Party-follow ticks are identified by the kind string alone; they are not checked against an active recruitment contract or group.

## Cause record reader (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES)

`cause_record_reader.py` answers the usual behaviour-kit questions from one run's cause record (trail of a body, deaths by cause and killer, meals by source, refusals, bodies at the starving line with the food then known, need-harm, compare two runs); standard library only, and it refuses a record with no footer or with lost rows. Rows, switch and limits: `docs/observability/cause_record.md`. Tests: `tests/tools/test_cause_record_reader.py`.

## Review record reader: one body's timeline from a run's review record

`review_record_reader.py` reads a `review_record.jsonl` (docs/observability/review_record.md) with the standard library only.

    python3 tools/rpg_measure/review_record_reader.py itinerary FILE --entity ID [--from T] [--to T]
    python3 tools/rpg_measure/review_record_reader.py route FILE --entity ID [--format jsonl|csv]
    python3 tools/rpg_measure/review_record_reader.py world FILE [--every N]

Exit code: 0 whole record; 3 not whole (a gap, not closed, size cap, a counted loss), with what was read printed; 1 unreadable; 2 wrong command line.

What the reader derives, because the record does not carry it:

- **Arrival**: the position equals the target. A target that changes or clears first gives no arrival line. Lodging is its own line.
- **Fight**: hits of one unordered pair, ending at the last hit before 3 quiet ticks. The record has one hit row per victim a tick, credited to the first attacker, so a second attacker can be missing.
- **Gaps**: "ticks A to B missing"; a fight cut by one is "unknown after tick N", and a change first seen after one is "by tN".
- `level` is shown when the record carries it; a record written before it says UNKNOWN.
- A route's `action` column is the record's `work_kind`. Places have no names in the record: `kind#id`.
