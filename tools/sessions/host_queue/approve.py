"""Approval paths for the host queue (plan C3). Writes the v5 status/approved columns plus one ext row.

rpg-planner may approve any job (host_approve.sh stays its own, unwrapped path; this module also lets it approve through the
same ledger rules). The asking seat's own planner may approve only a plain non-measure job that passes the static checks and
only while no measure job is asked, approved or running. Write order: ext row first, then the ledger status, in one lock hold.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from tools.sessions.host_queue import classify, ext, ledger
from tools.sessions.host_queue.config import Config
from tools.sessions.host_queue.identity import Approver, Refusal, role_for_instance
from tools.sessions.roster import Role, Roster

RPG_PLANNER = "rpg-planner"
SEAT_COL, KIT_COL, SHA_COL, STATUS_COL = 1, 2, 3, 6  # zero-based


@dataclass(frozen=True)
class Approval:
    """Approval."""
    job_id: str
    job_class: str
    path: str
    approver: Approver


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    """Sha256 file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _kit_text(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def measure_active(root: Path, cfg: Config, repo_root: Path, roster: Roster, skip: str) -> str | None:
    """The id of a job asked, approved or running that is (or may be) a measure job; None when there is none."""
    table = ext.ext_table(root)
    for row in ledger.rows(root):
        if row[0] == skip or len(row) < 7 or row[6] not in {"asked", "approved", "running"}:
            continue
        sidecar = table.get(row[0])
        if sidecar is not None:
            if sidecar["class"] == "measure":
                return row[0]
            continue
        if row[6] != "asked":
            return row[0]  # approved or running without an ext row: only rpg-planner approves those, so it is measure
        asker = role_for_instance(roster, row[1])
        text = _kit_text(row[2])
        if asker is None or asker.domain == "rpg" or text is None or not classify.analyze(text, cfg, repo_root).planner_ok:
            return row[0]
    return None


def approve(  # noqa: PLR0913 - the public seam names every input the v5 approve command takes
        root: Path, job_id: str, approver: Approver, roster: Roster, cfg: Config, repo_root: Path,
            ticket: str = "-", standing_id: str = "-", wait: float = ledger.LOCK_WAIT_SECONDS) -> Approval:
    """Approve."""
    with ledger.locked(root, wait):
        row = ledger.get(root, job_id)
        if row is None or len(row) != ledger.COLUMNS:
            raise Refusal("ledger", f"no well-formed job {job_id}")
        if row[STATUS_COL] != "asked":
            raise Refusal("ledger", f"{job_id} is '{row[STATUS_COL]}', not 'asked'")
        kit = Path(row[KIT_COL])
        if not kit.is_file() or sha256_file(kit) != row[SHA_COL]:
            raise Refusal("ledger", f"kit is gone or changed since it was asked: {kit}")
        asker = role_for_instance(roster, row[SEAT_COL])
        analysis = classify.analyze(kit.read_text(encoding="utf-8"), cfg, repo_root)
        is_rpg = approver.role == RPG_PLANNER
        if not is_rpg:
            _planner_path_checks(root, job_id, approver, asker, analysis, cfg, repo_root, roster)
        job_class = "light" if any(Path(s.words[0]).name == "rpg_light.sh" for s in analysis.steps) else "heavy"
        if asker is None or asker.domain == "rpg" or analysis.rpg_only or not analysis.planner_ok:
            job_class = "measure"
        path = "standing" if standing_id != "-" else ("rpg" if is_rpg else "planner")
        ext.ext_table(root).upsert({
            "id": job_id, "class": job_class, "approver_role": approver.role, "approver_instance": approver.instance,
            "approval_path": path, "standing_id": standing_id, "approved_sha": row[SHA_COL], "ticket": ticket,
        })
        ledger.set_columns_unlocked(root, job_id, {ledger.STATUS_COL: "approved", ledger.APPROVED_COL: _now()})
    return Approval(job_id, job_class, path, approver)


def _planner_path_checks(  # noqa: PLR0913 - one check per input; a bundle type would hide which input a rule reads
        root: Path, job_id: str, approver: Approver, asker: Role | None, analysis: classify.Analysis,
                         cfg: Config, repo_root: Path, roster: Roster) -> None:
    if approver.function != "planner":
        raise Refusal("approver", f"{approver.role} is not a planner; only a planner or rpg-planner approves")
    if asker is None:
        raise Refusal("approver", "the asking seat is not in the roster, so it has no planner")
    if asker.domain == "rpg":
        raise Refusal("class", "rpg-lane kits need rpg-planner")
    if approver.domain != asker.domain:
        raise Refusal("approver", f"{approver.role} is not the planner of {asker.role} (domain {asker.domain})")
    if analysis.rpg_only:
        raise Refusal("class", "this kit runs measure/sim/probe steps (" + "; ".join(analysis.rpg_reasons) + "): rpg-planner approves it")
    if analysis.refusals:
        raise Refusal("planner-path", "; ".join(analysis.refusals))
    other = measure_active(root, cfg, repo_root, roster, job_id)
    if other:
        raise Refusal("measure-active", f"{other} is a measure job asked, approved or running; a plain job waits (RPG first)")
