"""Approval paths for the host queue (plan C3). Writes the v5 status/approved columns plus one ext row.

rpg-planner may approve any job (host_approve.sh stays its own, unwrapped path; this module also lets it approve through the
same ledger rules). The asking seat's own planner may approve only a plain non-measure job that passes the static checks and
only while no measure job is asked, approved or running. Write order: ext row first, then the ledger status, in one lock hold.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools.sessions.host_queue import classify, ext, ledger
from tools.sessions.host_queue.config import Config
from tools.sessions.host_queue.identity import Approver, Refusal, role_for_instance
from tools.sessions.roster import Role, Roster

RPG_PLANNER = "rpg-planner"
SEAT_COL, KIT_COL, SHA_COL, ENV_COL, STATUS_COL = 1, 2, 3, 5, 6  # zero-based
MEASURE_VALUE = "MEASURE_WANT="  # the value that makes worker_check_kit.sh run a measurement script
MEMORY_VALUE = f"{classify.MEMORY_NAME}="  # the value that raises a kit's memory limit above the planner path's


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


def _analyze_job(row: list[str], text: str, cfg: Config, repo_root: Path) -> classify.Analysis:
    """What the kit runs, plus what the job's own values make it run: the kit's text alone shows neither a measurement nor a raised memory limit."""
    analysis = classify.analyze(text, cfg, repo_root)
    asked = [v for v in row[ENV_COL].split() if v.startswith((MEASURE_VALUE, MEMORY_VALUE)) and not v.endswith("=")]
    analysis.rpg_reasons.extend(f"asked with {v}" for v in asked)
    return analysis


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
        if asker is None or asker.domain == "rpg" or text is None or not _analyze_job(row, text, cfg, repo_root).planner_ok:
            return row[0]
    return None


def resolve_caps(cfg: Config, is_rpg: bool, cap_minutes: int | None, cap_mem_mb: int | None) -> tuple[int, int]:
    """The cap a job runs under, as (minutes, MB). rpg-planner must name both, with no default, within the host ceilings.
    The planner path (and a standing approval) defaults to the planner-path cap in host_queue.yaml and may only ask for less."""
    if is_rpg:
        if cap_minutes is None or cap_mem_mb is None:
            raise Refusal("cap", "rpg-planner approval needs --cap-minutes and --cap-mem-mb (no default cap)")
        limit_min, limit_mem = cfg.max_cap_minutes, cfg.max_cap_memory_mb
    else:
        limit_min, limit_mem = cfg.max_job_seconds // 60, cfg.max_memory_bytes // (1024 * 1024)
        cap_minutes = limit_min if cap_minutes is None else cap_minutes
        cap_mem_mb = limit_mem if cap_mem_mb is None else cap_mem_mb
    if cap_minutes < 1 or cap_mem_mb < 1:
        raise Refusal("cap", "a cap must be at least 1 minute and 1 MB")
    if cap_minutes > limit_min or cap_mem_mb > limit_mem:
        raise Refusal("cap", f"cap {cap_minutes} min / {cap_mem_mb} MB is above the ceiling {limit_min} min / {limit_mem} MB")
    return cap_minutes, cap_mem_mb


def expire_stale_unlocked(root: Path, cfg: Config, now: datetime | None = None) -> list[str]:
    """Mark every `asked` row older than cfg.stale_ask_hours as `expired` (an audit row names its seat). Only `asked` rows:
    an approved or running row, or one approved after it was asked, is never touched. Caller holds the ledger lock."""
    when = now or datetime.now(timezone.utc)
    done = []
    for row in ledger.rows(root):
        if len(row) != ledger.COLUMNS or row[STATUS_COL] != "asked":
            continue
        try:
            asked = datetime.strptime(row[10], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if when - asked > timedelta(hours=cfg.stale_ask_hours):
            at = when.strftime("%Y-%m-%dT%H:%M:%SZ")
            reason = f"asked {row[10]} by {row[SEAT_COL]}, older than {cfg.stale_ask_hours} h"
            ext.append_audit(root, at, "expire", row[0], "-", "system", "expiry", reason)
            ledger.set_columns_unlocked(root, row[0], {ledger.STATUS_COL: "expired", ledger.LAST_COL: reason})
            done.append(row[0])
    return done


def approve(  # noqa: PLR0913 - the public seam names every input the v5 approve command takes
        root: Path, job_id: str, approver: Approver, roster: Roster, cfg: Config, repo_root: Path,
            ticket: str = "-", standing_id: str = "-", wait: float = ledger.LOCK_WAIT_SECONDS,
            cap_minutes: int | None = None, cap_mem_mb: int | None = None, now: datetime | None = None) -> Approval:
    """Approve. A stale `asked` row is expired first (it no longer counts as measure-active); the cap row is written before
    the status flips to approved, in the same lock hold."""
    with ledger.locked(root, wait):
        expire_stale_unlocked(root, cfg, now)
        row = ledger.get(root, job_id)
        if row is None or len(row) != ledger.COLUMNS:
            raise Refusal("ledger", f"no well-formed job {job_id}")
        if row[STATUS_COL] != "asked":
            raise Refusal("ledger", f"{job_id} is '{row[STATUS_COL]}', not 'asked'")
        kit = Path(row[KIT_COL])
        if not kit.is_file() or sha256_file(kit) != row[SHA_COL]:
            raise Refusal("ledger", f"kit is gone or changed since it was asked: {kit}")
        asker = role_for_instance(roster, row[SEAT_COL])
        analysis = _analyze_job(row, kit.read_text(encoding="utf-8"), cfg, repo_root)
        is_rpg = approver.role == RPG_PLANNER
        if not is_rpg:
            _planner_path_checks(root, job_id, approver, asker, analysis, cfg, repo_root, roster)
        job_class = "light" if any(Path(s.words[0]).name == "rpg_light.sh" for s in analysis.steps) else "heavy"
        if asker is None or asker.domain == "rpg" or analysis.rpg_only or not analysis.planner_ok:
            job_class = "measure"
        path = "standing" if standing_id != "-" else ("rpg" if is_rpg else "planner")
        minutes, mem_mb = resolve_caps(cfg, is_rpg, cap_minutes, cap_mem_mb)
        if ext.caps_table(root).get(job_id) is not None:
            raise Refusal("cap", f"{job_id} already has a cap row; a cap is written once")
        ext.caps_table(root).upsert({"id": job_id, "minutes": str(minutes), "memory_mb": str(mem_mb),
                                     "lane": "short" if minutes <= cfg.short_lane_max_minutes else "long",
                                     "set_by": approver.instance, "set_at": _now()})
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
