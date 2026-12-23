"""Prune host_runs/<id> of closed non-measure jobs. A data delete, so it lists by default.

`plan()` never deletes. `apply()` refuses unless the owner-approved policy is recorded in registries/host_queue.yaml
(`prune.owner_approval_ref`). Candidates: an ext row proves class light or heavy (no ext row = measure or pre-port: kept); the job
ended or stopped at least min_age_days ago; its ticket is closed and its qNN is not cited in an open PR (an unanswerable lookup
counts as cited); the folder holds no `keep` mark. It touches only host_runs/<id>.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools.sessions.host_queue import approve, ext, ledger
from tools.sessions.host_queue.config import Config

LOG = "host_queue_prune.log"
_FMT = "%Y-%m-%dT%H:%M:%SZ"
ENDED_COL = 13


@dataclass(frozen=True)
class Candidate:
    """Candidate."""
    job_id: str
    bytes: int


@dataclass(frozen=True)
class Skip:
    """Skip."""
    job_id: str
    reason: str


def _size(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def plan(root: Path, cfg: Config, ticket_closed: Callable[[str], bool], pr_cited: Callable[[str], bool],  # noqa: C901 - one flat list of prune conditions, each named in the report
         now: datetime | None = None) -> tuple[list[Candidate], list[Skip]]:
    """Plan."""
    when = now or datetime.now(timezone.utc)
    table = ext.ext_table(root)
    picked, skipped = [], []
    for row in ledger.rows(root):
        job_id = row[0]
        folder = root / "host_runs" / job_id
        if len(row) != ledger.COLUMNS or not folder.is_dir():
            continue
        side = table.get(job_id)
        if side is None:
            skipped.append(Skip(job_id, "no ext row: measure or pre-port, kept"))
        elif side["class"] == "measure":
            skipped.append(Skip(job_id, "measure class, kept"))
        elif side["pruned_at"] != "-":
            continue
        elif row[approve.STATUS_COL] not in ledger.CLOSED_STATUSES:
            skipped.append(Skip(job_id, f"status {row[approve.STATUS_COL]}, not closed"))
        elif (folder / "keep").exists():
            skipped.append(Skip(job_id, "keep mark"))
        else:
            ended = _parse(row[ENDED_COL])
            if ended is None or when - ended < timedelta(days=cfg.prune_min_age_days):
                skipped.append(Skip(job_id, f"younger than {cfg.prune_min_age_days} days or no end time"))
            elif side["ticket"] == "-" or not ticket_closed(side["ticket"]):
                skipped.append(Skip(job_id, "its ticket is open or unknown"))
            elif pr_cited(job_id):
                skipped.append(Skip(job_id, "cited in an open PR (or the lookup failed)"))
            else:
                picked.append(Candidate(job_id, _size(folder)))
    return picked, skipped


def _parse(ts: str) -> datetime | None:
    try:
        return datetime.strptime(ts, _FMT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def apply(root: Path, cfg: Config, candidates: list[Candidate], now: datetime | None = None) -> list[Candidate]:
    """Apply."""
    if cfg.prune_requires_owner and not cfg.prune_owner_ref:
        raise PermissionError("prune --apply refused: the prune policy has no recorded owner approval (registries/host_queue.yaml prune.owner_approval_ref)")
    stamp = (now or datetime.now(timezone.utc)).strftime(_FMT)
    done = []
    with ledger.locked(root):
        table = ext.ext_table(root)
        for cand in candidates:
            folder = root / "host_runs" / cand.job_id
            if folder.parent != root / "host_runs" or not folder.is_dir():
                continue
            side = table.get(cand.job_id)
            if side is None or side["class"] == "measure":
                continue
            shutil.rmtree(folder)
            ext.caps_table(root).delete(cand.job_id)
            table.upsert({**side, "pruned_at": stamp, "pruned_bytes": str(cand.bytes)})
            with open(root / LOG, "a", encoding="utf-8") as fh:
                fh.write(f"{stamp}\t{cand.job_id}\t{cand.bytes}\n")
            done.append(cand)
    return done
