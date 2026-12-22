#!/usr/bin/env python3
"""Parallel-run check of the monitoring store against the git shards (TCK-20261220-MONITORING-ROWS-OUT-OF-GIT).

`python3 tools/agent-monitoring/monitoring_store_compare.py --since 2026-12-23T00:00:00Z [--week 2026-W52]`

For each moved kind it counts the rows at or after `--since` (the time the dual write reached this host) in the
store and in git, and matches them line by line, duplicates counted. Git rows live in several checkouts at once, so
the git side of one file is the union, over every worktree of this clone, of that file and of the week's folded
`<kind>.jsonl`. Exit 1 when a row is on one side only. With `--week` it also renders that week's retro from each
side and exits 1 when they differ. The token report reads session transcripts, not these rows, so it has no
second side to compare. The store size is printed. Read-only for both sides.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parents[1]
for _entry in (str(_REPO_ROOT), str(_HERE)):
    if _entry not in sys.path:
        sys.path.append(_entry)

import monitoring_store as store  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402


def checkouts(root: Path) -> list[Path]:
    """The main checkout and every worktree of the clone `root` belongs to."""
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=str(root), capture_output=True, text=True,
                         check=True).stdout
    return [Path(line[len("worktree "):]) for line in out.splitlines() if line.startswith("worktree ")]


def _lines(path: Path, since: str) -> Counter:
    """The file's rows at or after `since`, as a multiset of whole lines; a line with no readable `ts` is skipped."""
    found: Counter = Counter()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return found
    for line in text.splitlines():
        try:
            ts = json.loads(line).get("ts")
        except (ValueError, AttributeError):
            continue
        if isinstance(ts, str) and ts >= since:
            found[line] += 1
    return found


def collect(store_data: Path, git_data: list[Path], kind: str, since: str) -> tuple[dict, dict]:
    """({(week, file name): store rows}, {(week, file name): git rows}) for one kind."""
    names = {(p.parent.name, p.name) for data in [store_data, *git_data] for p in data.glob(f"*/*.{kind}.jsonl")}
    ours: dict = {}
    theirs: dict = {}
    for week, name in sorted(names):
        mine = _lines(store_data / week / name, since)
        git: Counter = Counter()
        for data in git_data:
            git |= _lines(data / week / name, since)
        if mine - git:  # folded since it was written: the row is in the week's `<kind>.jsonl` now
            folded: Counter = Counter()
            for data in git_data:
                folded |= _lines(data / week / f"{kind}.jsonl", since)
            git |= mine & folded
        if mine or git:
            ours[week, name] = mine
            theirs[week, name] = git
    return ours, theirs


def compare(store_data: Path, git_data: list[Path], since: str) -> tuple[list[dict], dict]:
    """One row of counts per moved kind, and the collected rows by kind."""
    table, rows = [], {}
    for kind in store.MOVED_KINDS:
        ours, theirs = collect(store_data, git_data, kind, since)
        rows[kind] = (ours, theirs)
        table.append({"kind": kind, "store": sum(sum(c.values()) for c in ours.values()),
                      "git": sum(sum(c.values()) for c in theirs.values()),
                      "store_only": sum(sum((c - theirs[k]).values()) for k, c in ours.items()),
                      "git_only": sum(sum((c - ours[k]).values()) for k, c in theirs.items())})
    return table, rows


def _side_dir(base: Path, rows: dict, side: int) -> Path:
    """A data root holding one side's rows of the moved kinds, sorted so both sides are written the same way."""
    for kind, pair in rows.items():
        for (week, name), found in pair[side].items():
            if found:
                (base / week).mkdir(parents=True, exist_ok=True)
                (base / week / name).write_text("".join(line + "\n" for line in sorted(found.elements())),
                                                encoding="utf-8")
    base.mkdir(parents=True, exist_ok=True)
    return base


def retro_text(data_dir: Path, week: str, out_dir: Path) -> str:
    """The week's retro report with the moved kinds read from `data_dir`; runs and events stay this checkout's."""
    import generate_retro as retro  # noqa: PLC0415 - heavy, only with --week

    saved = retro.DEFAULT_TOOLS_FILE, retro.RETRO_DIR, retro.DEFAULT_DB_PATH, sys.argv
    # its own index file too: the shared one is rebuilt when a source is newer, and must not get one side's rows
    retro.DEFAULT_TOOLS_FILE, retro.RETRO_DIR, retro.DEFAULT_DB_PATH = data_dir, out_dir, out_dir / "index.db"
    sys.argv = ["generate_retro.py", "--week", week]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            retro.main()
    finally:
        retro.DEFAULT_TOOLS_FILE, retro.RETRO_DIR, retro.DEFAULT_DB_PATH, sys.argv = saved
    report = (out_dir / f"RETRO-{week}.md").read_text(encoding="utf-8")
    report = report.replace(str(data_dir), "<data>").replace(str(out_dir), "<out>")
    return "\n".join(line for line in report.splitlines() if not line.startswith(("Generated", "_Generated")))


def store_size(store_data: Path) -> tuple[int, int]:
    """(files, bytes) under the store."""
    sizes = [p.stat().st_size for p in store_data.rglob("*") if p.is_file()]
    return len(sizes), sum(sizes)


def main(argv: list[str] | None = None) -> int:
    """Print the comparison; 0 when both sides agree, 1 when they differ, 2 outside a repository."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", required=True, help="ISO time the dual write reached this host.")
    parser.add_argument("--week", help="Also compare that ISO week's retro report from each side.")
    args = parser.parse_args(argv)
    store_data = store.store_data_dir(_REPO_ROOT)
    if store_data is None:
        print("ERROR: no git common directory", file=sys.stderr)
        return 2
    git_data = [c / AGENT_MONITORING / "data" for c in checkouts(_REPO_ROOT)]
    table, rows = compare(store_data, git_data, args.since)
    print("kind             store    git  store_only  git_only")
    for r in table:
        print(f"{r['kind']:<15}{r['store']:>7}{r['git']:>7}{r['store_only']:>12}{r['git_only']:>10}")
    differs = any(r["store_only"] or r["git_only"] for r in table)
    if args.week:
        with tempfile.TemporaryDirectory() as tmp:
            texts = [retro_text(_side_dir(Path(tmp) / f"side{i}", rows, i), args.week, Path(tmp) / f"out{i}")
                     for i in (0, 1)]
        print(f"retro {args.week}: {'identical' if texts[0] == texts[1] else 'DIFFERENT'} from store and git")
        differs = differs or texts[0] != texts[1]
    files, size = store_size(store_data)
    print(f"store: {files} files, {size / 1e6:.2f} MB at {store_data}")
    return 1 if differs else 0


if __name__ == "__main__":
    raise SystemExit(main())
