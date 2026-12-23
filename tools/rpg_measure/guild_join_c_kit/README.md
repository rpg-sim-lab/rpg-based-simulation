# Guild join C: trace kit and compact tables

Evidence for TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES. Not for merge.

Trees: base 282d72a37, head a8961edb6 (guild join C), each also with the sweep fix (`trace/sweep-fix.patch`, `git diff 16a5ac86d c25326c88 -- src data config`).
The scripts name absolute paths of the ubuntu host (/data/vboxuser/guild-join-c-kit). The raw per-tick files are not here; they stay on that host.

- `run.sh`: smoke and cells. It also needs `tools/rpg_measure` and `tools/test_architecture/pinned_runner.py` of a8961edb6 beside it.
- `trace/`: `trace.sh` and `spy.sh` run one pair (spy.sh adds the goal queue spy); `check_rows.py` compares an arm with the GitHub SimQ rows and comes first; the rest only read.
- `tables/*.queue.txt`: due turns by outcome, and the longest run of cut due turns per body against the bound N - 1.
- `tables/*.diff.out`, `*.fight.out`, `who_fought_scout_17.txt`: base against head.
- `tables/trace3_unit_selfmodel_pilot.txt`, `tables/smoke.txt`, `tables/compare.out` (SimQ cells that moved).
- `longrun/`: the reader of runs 51399336349 (ref, c25326c88) and 51402597749 (new, b1750f2ce), fixed by hash before either was opened, and its test on main's run against itself.
