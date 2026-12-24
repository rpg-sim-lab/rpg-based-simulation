# Behaviour kit

`python -m tools.test_architecture.behaviour_kit run --base <sha> --head <sha> --out <dir> --work-root <dir> --host-gate <busy_gate script>` runs the standard behaviour checks of one change, base against head, in series, and writes `report.md` and `report.json`. Exit 0 = clean, 1 = findings, 2 = a STOP (something did not run to its summary), 9 = host busy.

Stages and their config (`default.yaml`, a reviewed data edit): `static` (ruff, code health, mypy, import contracts), `cells`, `tests`, `simq` (hand step).

## The tests stage

- Selection: `git diff --name-only base head` picks test directories by touched `src/` package (`tests.domains`), the integration tree for kernel-reached packages, the `always` directories, changed test files, and every test file that names a changed module as a whole word. Every selected target is listed in the report with its reasons; packages with no directory are listed as uncovered.
- Run: one pytest per group on head, `-m "not slow and not extra_slow"` (owner #1093 8024911069; set `tests.marker` to `not extra_slow` to run @slow), `-n 1`, the host gate before each command. A group that does not account for every selected test, has no summary or shows INTERNALERROR is a STOP.
- Reds: each red id is rerun alone on head and on base. Red on head only = FINDING; red on both = pre-existing. More than `red_rerun_cap` (40) reds = STOP with the rest listed.
- The @slow tests are listed in the report (collected vs ran, from each group's `-v` output; a collected id with no outcome line is a STOP) and in `slow_tests.txt`.

## The cells stage

- Every world x seed runs on base and on head through one probe (`tools/rpg_measure/behaviour_probes/cell_probe.py`), then a `state_hash`-only twin on head for the first seed of each world. Each base and head pair gets its first differing hashed tick.
- With the cause record on (the default) the report prints deaths by cause, victim and killer for every base and head cell, from the tallies in the cell jsons. A missing or refused record reads "not measured", never 0, and stops the run only when a spy of that cell has `NEEDS_CAUSE_RECORD`. No finding or limit comes from the numbers.
- Spies live in `tools/rpg_measure/behaviour_probes/spies/` (the API is in its `__init__.py`). A spy's summary can add FINDINGS and STOPs; summaries run only on a complete base and head matrix, and one that raises is a STOP.
- A patch spy on a module-level function is blind, hence a STOP, when a loaded `src` module imported that function by name. A reference held in a dict, a closure or a default argument is not seen.
- A cells job pins each spy file, its summary and data files and its target modules; any difference stops before the first cell.
- Job settings, all optional (absent = the config's value): `--worlds`, `--seeds`, `--ticks`, `--spies`, `--hash-every`, `--twin-all` (twin every head cell; use it for a new probe version), `--recording off` (observability OFF and `no_replay` on every cell), `--cause-record off` (no record and no death table; on is the default: each base and head cell writes its own cause record into a fresh directory, and twins never do).
- `cells.timing` is parsed but not used yet: the tick-time medians are a follow-up ticket.

## Queue jobs

A queue job (one host slot per job) names its slot id from its own directory:

```bash
qid=$(basename "$(dirname "$(readlink -f "$0")")"); [[ $qid =~ ^q[0-9]+$ ]] || qid=unknown
BEHAVIOUR_KIT_HOST_SLOT_ID="queue $qid"
```

Set `tests.roots` in a copy of the config to run one directory root per job.

## Restarting a stopped run

A rendered `kit.sh` can be restarted in its own job directory, for example after rc 9. `run` accepts a non-empty `--out` only when `attempt.json` there names the same base, head, config sha256 and kit head; anything else is refused and the message says what differs.

- Only cells that passed are reused (`cells/<label>.passed` holds the sha256 of the cell json). A half-written json, a cell with a STOP and both cells of a twin mismatch run again.
- A STOP from a spy's summary is not cleared by a restart: a summary depends only on the cell jsons, which are reused. Use a new job directory.
- Everything else from the earlier attempt moves into `attempt_<N>/` and is never deleted. Static and tests start again.
- The job keeps the earlier `kit.out` and `time.out` as `kit.out.<n>` and `time.out.<n>`. The report header says `resumed attempt N`.
