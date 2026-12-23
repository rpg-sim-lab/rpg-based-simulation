#!/usr/bin/env python3
"""Copy the rows that exist only in the host store into git (TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD).

`python3 tools/agent-monitoring/monitoring_store_export.py --week 2026-W52` (or `--all`, the current week included)

`only/<week>/<kind>.jsonl` becomes `data/<week>/<host-id>@store.<kind>.jsonl` in this checkout; commit that file.
It is also the marker readers go by: they take the store's rows after the ones it holds, so a tree without the
commit still reads every row from the store and no row is counted twice. A git file that is not a byte prefix of
the store file is left alone and reported. A second run adds nothing. Exit 1 when a file was refused.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parents[1]
for _entry in (str(_REPO_ROOT), str(_HERE)):
    if _entry not in sys.path:
        sys.path.append(_entry)

import monitoring_store as store  # noqa: E402
import writer  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402


def complete_lines(path: Path) -> bytes:
    """The file's bytes up to its last newline, read under the writer's lock, so no append is half read."""
    lock = writer._lock_path_for(path)
    writer._acquire_lock(lock)
    try:
        data = path.read_bytes()
    finally:
        writer._release_lock(lock)
    return data[: data.rfind(b"\n") + 1]


def pending_weeks(checkout: Path) -> list[str]:
    """The weeks the store holds `store`-mode rows for, oldest first."""
    base = store.only_dir(checkout)
    return [] if base is None else sorted(p.name for p in base.glob("*") if p.is_dir())


def export(checkout: Path, weeks: list[str] | None = None) -> dict:
    """Export `weeks` (every week when None) into `checkout`. `written` lists (git file, rows added), `refused` the
    git files that differ from the store, `errors` the store files that could not be read."""
    result: dict = {"written": [], "refused": [], "errors": []}
    base = store.only_dir(checkout)
    if base is None:
        return result
    for week in pending_weeks(checkout) if weeks is None else weeks:
        for kind in store.MOVED_KINDS:
            source = base / week / f"{kind}.jsonl"
            if not source.is_file():
                continue
            try:
                data = complete_lines(source)
                if not data:
                    continue
                name = f"{store.host_id(checkout, create=True)}{store.EXPORT_MARK}{kind}.jsonl"
                target = checkout / AGENT_MONITORING / "data" / week / name
                held = target.read_bytes() if target.exists() else b""
                if not data.startswith(held):
                    result["refused"].append(target)
                    continue
                if data == held:
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_name(f"{target.name}.{os.getpid()}.exporting")
                tmp.write_bytes(data)
                os.replace(tmp, target)
                result["written"].append((target, data[len(held):].count(b"\n")))
            except (OSError, TimeoutError) as exc:
                result["errors"].append(f"{source}: {type(exc).__name__}: {exc}")
    return result


def report(result: dict) -> list[str]:
    """The export's outcome, one line per file."""
    lines = [f"store export: {rows} row(s) into {target.parent.name}/{target.name}"
             for target, rows in result["written"]]
    lines += [f"store export REFUSED: {target} is not a prefix of the store file; left as it is"
              for target in result["refused"]]
    return lines + [f"store export FAILED: {error}" for error in result["errors"]]


def main(argv: list[str] | None = None) -> int:
    """Export one week or all of them; 1 when a file was refused or could not be read."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--week", help="ISO week id, e.g. 2026-W52.")
    which.add_argument("--all", action="store_true", help="Every week in the store, the current one included.")
    args = parser.parse_args(argv)
    result = export(_REPO_ROOT, None if args.all else [args.week])
    print("\n".join(report(result)) or "store export: nothing to add")
    return 1 if result["refused"] or result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
