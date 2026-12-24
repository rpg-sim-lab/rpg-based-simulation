#!/usr/bin/env python3
"""Parallel-run check of the monitoring store against the git shards (TCK-20261220-MONITORING-ROWS-OUT-OF-GIT).

`python3 tools/agent-monitoring/monitoring_store_compare.py --since 2026-12-23T00:00:00Z [--week 2026-W52]`

For each moved kind it counts the rows at or after `--since` (the time the dual write reached this host) in the
store and in git, and matches them line by line, duplicates counted. Git rows live in several checkouts at once, so
the git side of one file is the union, over every worktree of this clone, of that file and of the week's folded
`<kind>.jsonl`. A store row that no checkout has is then looked for in the same two files on every branch and
remote-tracking ref (a worktree that switched branch takes its committed rows with it); a row found there counts
as present in git and is listed apart with a ref that holds it. A git file the store has no file for is another host's (or older code's): it is listed apart and
fails only when its branch is checked out in a worktree of this clone. Exit 1 when a row is on one side only; each
such file is printed. Weeks that end before `--since` are not read. Run it before a week is closed: after the fold,
a row the store lost cannot be told from another host's. With `--week` it also renders that week's retro from each
side and exits 1 when they differ. The token report reads session transcripts, not these rows, so it has no second
side to compare. The store size is printed. Read-only for both sides.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parents[1]
for _entry in (str(_REPO_ROOT), str(_HERE)):
    if _entry not in sys.path:
        sys.path.append(_entry)

import monitoring_batch_identifier as batches  # noqa: E402
import monitoring_store as store  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

_WEEK_DIR = re.compile(r"\d{4}-W\d{2}$")


def checkouts(root: Path) -> list[Path]:
    """The main checkout and every worktree of the clone `root` belongs to."""
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=str(root), capture_output=True, text=True,
                         check=True).stdout
    return [Path(line[len("worktree "):]) for line in out.splitlines() if line.startswith("worktree ")]


def _lines(path: Path, since: str) -> Counter:
    """The file's rows at or after `since`, as a multiset of whole lines; a line with no readable `ts` is skipped."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return Counter()
    return _rows_in(text, since)


def _rows_in(text: str, since: str) -> Counter:
    found: Counter = Counter()
    for line in text.splitlines():
        try:
            ts = json.loads(line).get("ts")
        except (ValueError, AttributeError):
            continue
        if isinstance(ts, str) and ts >= since:
            found[line] += 1
    return found


def local_batches(roots: list[Path]) -> set[str]:
    """The batch names of the branches checked out in the clone's worktrees (read from HEAD; writes nothing)."""
    branches = (batches._branch_from_head_file(root) for root in roots)
    return {batches.sanitize_for_filename(branch) for branch in branches if branch}


def index_files(data_dirs: list[Path], first_week: str) -> dict[tuple[str, str], list[Path]]:
    """{(week, file name): paths} of the `.jsonl` files of every week from `first_week` on; older weeks are not listed."""
    found: dict[tuple[str, str], list[Path]] = defaultdict(list)
    for data in data_dirs:
        for week_dir in data.glob("*"):
            if _WEEK_DIR.match(week_dir.name) and week_dir.name >= first_week:
                for path in week_dir.glob("*.jsonl"):
                    found[week_dir.name, path.name].append(path)
    return found


def _union(paths: list[Path], since: str) -> Counter:
    rows: Counter = Counter()
    for path in paths:
        rows |= _lines(path, since)
    return rows


def collect(store_files: dict, git_files: dict, kind: str, since: str, local: set[str]) -> tuple[dict, dict, dict]:
    """({file: store rows}, {file: git rows}, {file: git rows the store is not expected to hold}), file = (week, name)."""
    suffix = f".{kind}.jsonl"
    ours: dict = {}
    theirs: dict = {}
    elsewhere: dict = {}
    for key in sorted(k for k in {*store_files, *git_files} if k[1].endswith(suffix)):
        mine = _union(store_files.get(key, []), since)
        git = _union(git_files.get(key, []), since)
        if key not in store_files and key[1][: -len(suffix)] not in local:
            if git:
                elsewhere[key] = git
            continue
        if mine - git:  # folded since it was written: the row is in the week's `<kind>.jsonl` now
            git |= mine & _union(git_files.get((key[0], f"{kind}.jsonl"), []), since)
        if mine or git:
            ours[key] = mine
            theirs[key] = git
    return ours, theirs, elsewhere


def _git_bytes(root: Path, args: list[str], lines: list[str]) -> bytes:
    return subprocess.run(["git", *args], cwd=str(root), input="".join(f"{line}\n" for line in lines).encode(),
                          capture_output=True, check=True).stdout


def _blobs_on_refs(root: Path, paths: list[str]) -> dict[str, dict[str, str]]:
    """{path: {blob id: first ref holding it}} over the clone's local and remote-tracking refs, in two git processes."""
    refs = _git_bytes(root, ["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"], []).decode().split()
    asked = [(path, ref) for path in paths for ref in refs]
    answers = _git_bytes(root, ["cat-file", "--batch-check=%(objectname)"],
                         [f"{ref}:{path}" for path, ref in asked]).decode().splitlines()
    found: dict[str, dict[str, str]] = defaultdict(dict)
    for (path, ref), answer in zip(asked, answers):
        if not answer.endswith(" missing"):
            found[path].setdefault(answer, ref)
    return found


def _blob_texts(root: Path, blobs: list[str]) -> dict[str, str]:
    out = _git_bytes(root, ["cat-file", "--batch"], blobs)
    texts: dict[str, str] = {}
    at = 0
    for blob in blobs:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[-1])
        texts[blob] = out[end + 1:end + 1 + size].decode("utf-8", errors="replace")
        at = end + size + 2
    return texts


def rows_on_refs(root: Path, missing: dict[tuple[str, str, str], tuple[Counter, Counter]],
                 since: str) -> tuple[dict[tuple[str, str, str], Counter], list[tuple[str, str, int, str]]]:
    """Of the store rows the checkouts fall short of, what the refs add: (rows per key, [(week, file, count, ref)]).

    `missing` is {(kind, week, file name): (store rows, checkout rows)}. A ref's copy of the file and of the week's
    `<kind>.jsonl` are read. The checkouts are one more copy: git holds a row as often as the copy that holds it
    most, never the sum, so the same committed row read from a checkout and from its ref counts once.
    """
    if not missing:
        return {}, []
    data = (AGENT_MONITORING / "data").as_posix()
    wanted = {key: [f"{data}/{key[1]}/{key[2]}", f"{data}/{key[1]}/{key[0]}.jsonl"] for key in missing}
    on_refs = _blobs_on_refs(root, sorted({path for paths in wanted.values() for path in paths}))
    texts = _blob_texts(root, sorted({blob for blobs in on_refs.values() for blob in blobs}))
    held: dict = {}
    listed: list[tuple[str, str, int, str]] = []
    for key, (rows, checked_out) in missing.items():
        copies = [(ref, _rows_in(texts[blob], since) & rows)
                  for path in wanted[key] for blob, ref in on_refs.get(path, {}).items()]
        found = checked_out & rows
        added: Counter = Counter()
        # the copy with the most of what is still unaccounted for first, so as few refs as possible are named
        while copies:
            ref, best = max(copies, key=lambda copy: sum((copy[1] - found).values()))
            new = best - found
            if not new:
                break
            listed.append((key[1], key[2], sum(new.values()), ref))
            found |= best
            added += new
        if added:
            held[key] = added
    return held, listed


def compare(store_data: Path, roots: list[Path], since: str) -> dict:
    """The comparison of the clone's store with the checkouts in `roots`, from `since` on.

    `table` is one row of counts per moved kind, `differing` the files with a row on one side only, `on_refs` the rows
    counted as in git although only a ref that no checkout has checked out holds them, `elsewhere` the
    git files the store is not expected to hold, `folded` the (week, kind) pairs already folded in some checkout, and
    `rows` the matched rows by kind.
    """
    first_week = datetime.fromisoformat(since.replace("Z", "+00:00")).strftime("%G-W%V")
    store_files = index_files([store_data], first_week)
    git_files = index_files([root / AGENT_MONITORING / "data" for root in roots], first_week)
    local = local_batches(roots)
    out: dict = {"table": [], "differing": [], "elsewhere": [], "folded": [], "rows": {}}
    missing: dict = {}
    for kind in store.MOVED_KINDS:
        ours, theirs, elsewhere = collect(store_files, git_files, kind, since, local)
        out["rows"][kind] = (ours, theirs)
        missing.update({(kind, *key): (ours[key], theirs[key]) for key in ours if ours[key] - theirs[key]})
        out["folded"] += sorted((week, kind) for week, name in git_files if name == f"{kind}.jsonl")
        out["elsewhere"] += [(week, name, sum(rows.values())) for (week, name), rows in elsewhere.items()]
    held, out["on_refs"] = rows_on_refs(roots[0], missing, since)
    for (kind, *key), rows in held.items():
        out["rows"][kind][1][tuple(key)] += rows
    for kind in store.MOVED_KINDS:
        ours, theirs = out["rows"][kind]
        only = [(key, sum((ours[key] - theirs[key]).values()), sum((theirs[key] - ours[key]).values())) for key in ours]
        out["differing"] += [(week, name, s, g) for (week, name), s, g in only if s or g]
        out["table"].append({"kind": kind, "store": sum(sum(c.values()) for c in ours.values()),
                             "git": sum(sum(c.values()) for c in theirs.values()),
                             "store_only": sum(s for _, s, _ in only), "git_only": sum(g for _, _, g in only)})
    return out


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
    result = compare(store_data, checkouts(_REPO_ROOT), args.since)
    rows = result["rows"]
    print("kind             store    git  store_only  git_only")
    for r in result["table"]:
        print(f"{r['kind']:<15}{r['store']:>7}{r['git']:>7}{r['store_only']:>12}{r['git_only']:>10}")
    for week, name, store_only, git_only in result["differing"]:
        print(f"differs: {week}/{name} store_only={store_only} git_only={git_only}")
    on_refs = result["on_refs"]
    print(f"in git only on a ref, not in a checkout: {sum(n for _, _, n, _ in on_refs)} rows")
    for week, name, count, ref in on_refs:
        print(f"  {week}/{name} rows={count} ref={ref}")
    elsewhere = result["elsewhere"]
    print(f"not written by the store on this host: {len(elsewhere)} files, {sum(n for _, _, n in elsewhere)} rows")
    for week, name, count in elsewhere:
        print(f"  {week}/{name} rows={count}")
    for week, kind in result["folded"]:
        print(f"WARNING: {week} has a folded {kind}.jsonl: a row the store lost that is only there does not show")
    differs = bool(result["differing"])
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
