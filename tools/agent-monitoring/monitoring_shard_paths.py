"""Single source of truth for "which files could hold real <kind> data" across every naming shape
this repo's monitoring shards have used (TCK-20260926-MONITORING-READ-PATH-CONSOLIDATION).

Mirrors `monitoring_batch_identifier.py`'s write-side consolidation, for the read side --
`TCK-20260925-MONITORING-STALE-READ-PATH-SWEEP` found and fixed 12 independent, narrow glob
call sites across 11 files that had never been widened from the bare per-week canonical shape
(`data/<week>/<kind>.jsonl`) to also match the per-identifier shape (`data/<week>/<id>.<kind>.jsonl`
-- per-ticket, historically; per-PR/branch, since `TCK-20260925-MONITORING-SHARD-PER-PR-KEY-FIX`),
and explicitly deferred consolidating them into one function. This module is that consolidation.

Lives here rather than in `monitoring_batch_identifier.py` -- that module's own scope is narrowly
"what identifier does this one write/read belong to" (git-branch/PR resolution with its own
detached-HEAD/sidecar fallback chain), unrelated to glob mechanics. This module's callers span a
much wider footprint (`tools/gate_checks/`, `tools/agent_replay_codex/`, `tools/agent-monitoring/`
itself, and `src/api/agent_ops_dashboard/`, which already reaches across into `tools/` for exactly
this reason) -- a new, narrowly-scoped sibling module matches that existing precedent rather than
deepening `monitoring_batch_identifier.py`'s own more specific responsibility.

`data_root`/`week_dir` is supplied by the caller and used as-is -- this module does not itself
resolve a relative root against the repo, so a CWD-relative `data_root` behaves exactly as CWD-
relative as it always would, silently returning `[]` from an unexpected CWD. Some real call sites
(`manifest.py`, `bash_command_mix.py`, `ingest.py`) anchor their own default to
`Path(__file__).resolve()...`; others (`record_events.py`, `done_checker_static.py`'s own several
`data_root: Path = Path("agent-working/agent-monitoring/data")` defaults) deliberately stay CWD-relative, matching
this project's established convention that every real entry point (hooks, CLI scripts, pytest) runs
with CWD already at the repo root -- and, for `record_events.py` specifically, matching that
file's own test suite's `monkeypatch.chdir(tmp_path)`-based isolation strategy, which a `__file__`-
anchored absolute root would break. An earlier version of the `record_events.py` migration wrongly
claimed switching its literal from `Path(".").glob(...)` to `Path("agent-working/agent-monitoring/data")` fixed
CWD-independence; it didn't (the two are behaviorally identical) -- corrected after review.
"""
from __future__ import annotations

import io
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import IO

for _entry in (str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)):
    if _entry not in sys.path:
        sys.path.append(_entry)

import monitoring_store as store  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402


def per_identifier_shard_paths(week_dir: Path, kind: str) -> list[Path]:
    """Every per-identifier `<id>.<kind>.jsonl` file in one week directory, excluding the bare
    canonical file -- the narrower question a consolidator needs (which files to fold INTO the
    canonical file, never the canonical file itself), not the full read picture `shard_paths()`
    answers below."""
    return sorted(week_dir.glob(f"*.{kind}.jsonl"))


def week_kind_paths(week_dir: Path, kind: str) -> list[Path]:
    """One week's `<kind>` files that exist: the bare weekly file first, then the per-branch shards."""
    bare = week_dir / f"{kind}.jsonl"
    return ([bare] if bare.is_file() else []) + per_identifier_shard_paths(week_dir, kind)


def shard_paths(data_root: Path, kind: str) -> list[Path]:
    """Every path that could hold real `<kind>` data across every week directory under
    `data_root`: the bare per-week canonical file (`<week>/<kind>.jsonl`) and every per-identifier
    file (`<week>/<id>.<kind>.jsonl`, via `per_identifier_shard_paths()` -- one glob call, not a
    second independent expression). Deterministic order -- canonical files first (sorted), then
    per-identifier files by week then filename -- not a single global sort across both groups, so
    a consumer that needs "canonical file last" or similar must not assume this is one flat sorted
    list. Returns an empty list if `data_root` doesn't exist or isn't a directory; never raises."""
    if not data_root.is_dir():
        return []
    return sorted(data_root.glob(f"*/{kind}.jsonl")) + [
        path
        for week_dir in sorted(p for p in data_root.iterdir() if p.is_dir())
        for path in per_identifier_shard_paths(week_dir, kind)
    ]


# Readers below also see the rows that exist only in the host store (`monitoring_store`, `store` mode). The functions
# above stay tree-only: a consolidator must never fold or delete a store file.


class StoreTail:
    """The store rows of one week and kind that this tree's export does not hold yet, read like a shard file.
    It has the part of `Path` the monitoring readers use and no more; it is never a path to write to."""

    def __init__(self, source: Path, week_dir: Path, name: str, held: bytes) -> None:
        self._source, self._held = source, held
        self.parent, self.name = week_dir, name

    def read_bytes(self) -> bytes:
        """The complete store lines after the ones the export holds."""
        data = self._source.read_bytes()
        data = data[: data.rfind(b"\n") + 1]
        # a git file that is not a prefix holds other rows, so none of these are in it
        return data[len(self._held):] if data.startswith(self._held) else data

    def read_text(self, encoding: str = "utf-8", errors: str | None = None) -> str:
        """`read_bytes`, decoded."""
        return self.read_bytes().decode(encoding, errors or "strict")

    def open(self, mode: str = "r", encoding: str | None = None, errors: str | None = None) -> IO:
        """The rows as an open file, text unless `mode` asks for bytes."""
        if "b" in mode:
            return io.BytesIO(self.read_bytes())
        return io.StringIO(self.read_text(encoding or "utf-8", errors))

    def stat(self) -> os.stat_result:
        """The store file's times, with the size of the tail."""
        found = list(self._source.stat())
        found[6] = len(self.read_bytes())  # st_size
        return os.stat_result(found)

    def exists(self) -> bool:
        """True: a tail is only built when it holds rows."""
        return True

    def is_file(self) -> bool:
        """True, like `exists`."""
        return True

    def __str__(self) -> str:
        return str(self.parent / self.name)

    def __lt__(self, other: "Path | StoreTail") -> bool:
        return (str(self.parent), self.name) < (str(other.parent), other.name)

    def __gt__(self, other: "Path | StoreTail") -> bool:
        return (str(self.parent), self.name) > (str(other.parent), other.name)


def store_checkout(data_root: Path) -> Path | None:
    """The checkout whose monitoring data directory `data_root` is; None for any other directory."""
    resolved = data_root.resolve()
    return resolved.parents[2] if resolved.parts[-3:] == (*AGENT_MONITORING.parts, "data") else None


def _store_of(data_root: Path) -> tuple[Path, str | None] | None:
    """(the `only/` directory, this clone's host id) when `data_root` is a checkout's monitoring data directory."""
    checkout = store_checkout(data_root)
    base = None if checkout is None else store.only_dir(checkout)
    if checkout is None or base is None or not base.is_dir():
        return None
    return base, store.host_id(checkout)


def _tail(found: tuple[Path, str | None], week_dir: Path, kind: str) -> list[StoreTail]:
    base, host = found
    source = base / week_dir.name / f"{kind}.jsonl"
    if not source.is_file():
        return []
    exported = week_dir / f"{host}{store.EXPORT_MARK}{kind}.jsonl"
    held = exported.read_bytes() if host and exported.is_file() else b""
    tail = StoreTail(source, week_dir, f"{host or 'host'}@only.{kind}.jsonl", held)
    return [tail] if tail.read_bytes() else []


def read_week_paths(week_dir: Path, kind: str) -> list:
    """`week_kind_paths()` plus the week's store rows."""
    paths: list = week_kind_paths(week_dir, kind)
    found = _store_of(week_dir.parent) if kind in store.MOVED_KINDS else None
    return paths if found is None else paths + _tail(found, week_dir, kind)


def read_week_dirs(data_root: Path) -> list[Path]:
    """Every week directory under `data_root`, plus the weeks only the store has rows for (not created)."""
    names = {p.name for p in data_root.iterdir() if p.is_dir()} if data_root.is_dir() else set()
    found = _store_of(data_root)
    if found is not None:
        names |= {p.name for p in found[0].iterdir() if p.is_dir()}
    return [data_root / name for name in sorted(names)]


def read_paths(data_root: Path, kind: str) -> list:
    """`shard_paths()` plus the store rows of every week: what a report or a live check reads."""
    paths: list = shard_paths(data_root, kind)
    found = _store_of(data_root) if kind in store.MOVED_KINDS else None
    if found is None:
        return paths
    return paths + [tail for week_dir in read_week_dirs(data_root) for tail in _tail(found, week_dir, kind)]


def unexported_rows(data_root: Path, include: Callable[[str], bool]) -> list[tuple[str, int]]:
    """[(week, rows)] the store holds and this tree's exports do not, oldest week first, over the weeks `include`
    accepts. It runs on every tool call, so a week it rejects is not read, and nor is a file whose export is the same
    size."""
    found = _store_of(data_root)
    if found is None:
        return []
    base, host = found
    out = []
    for week_dir in read_week_dirs(data_root):
        if not include(week_dir.name):
            continue
        rows = 0
        for kind in store.MOVED_KINDS:
            source = base / week_dir.name / f"{kind}.jsonl"
            exported = week_dir / f"{host}{store.EXPORT_MARK}{kind}.jsonl"
            if not source.is_file() or (exported.is_file() and exported.stat().st_size == source.stat().st_size):
                continue
            rows += sum(tail.read_bytes().count(b"\n") for tail in _tail(found, week_dir, kind))
        if rows:
            out.append((week_dir.name, rows))
    return out
