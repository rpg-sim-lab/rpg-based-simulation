"""Standing per-phase approval: one planner approval of a test wrapper for one run and phase (plan C3, A2).

A grant is a row in host_queue_standing.tsv: wrapper sha, directory roots, run id, phase, expiry. It ends at the earlier of
phase exit (the planner revokes it) and `expires_at` (at most max_standing_hours after the grant). A job matches when its kit
sha equals the wrapper sha and every pytest path of the kit lies inside the roots; a path it cannot read conservatively means
no claim. It never covers a rpg-only kit and yields to any pending measure job.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools.sessions.host_queue import approve, classify, ext, ledger
from tools.sessions.host_queue.config import Config
from tools.sessions.host_queue.identity import Approver, Refusal
from tools.sessions.roster import Roster

_FMT = "%Y-%m-%dT%H:%M:%SZ"


def _parse(ts: str) -> datetime | None:
    try:
        return datetime.strptime(ts, _FMT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def pytest_paths(analysis: classify.Analysis) -> list[str] | None:
    """Every test path the kit's pytest steps name; None when one cannot be read (variable, or a step with no path)."""
    paths: list[str] = []
    for step in analysis.steps:
        words = step.words
        if not any(Path(w).name in {"pytest", "py.test"} or w == "pytest" for w in words[:4]):
            continue
        found = [w for w in words if not w.startswith("-") and (w == "tests" or w.startswith("tests/"))]
        if not found or any("$" in w for w in found):
            return None
        paths += found
    return paths or None


def inside(path: str, roots: list[str]) -> bool:
    """Inside."""
    norm = path.rstrip("/")
    return any(norm == r.rstrip("/") or norm.startswith(r.rstrip("/") + "/") for r in roots)


def grant(root: Path, approver: Approver, wrapper: Path, roots: list[str], run_id: str, phase: str, hours: float,  # noqa: PLR0913 - the grant seam names every field of the standing record
          cfg: Config, repo_root: Path, now: datetime | None = None, wait: float = ledger.LOCK_WAIT_SECONDS) -> str:
    """Grant."""
    if approver.function != "planner" or approver.role == approve.RPG_PLANNER:
        raise Refusal("approver", "a standing approval is granted by the asking domain's planner (rpg-planner approves rpg kits one by one)")
    analysis = classify.analyze(wrapper.read_text(encoding="utf-8"), cfg, repo_root)
    if analysis.rpg_only:
        raise Refusal("class", "a wrapper that runs measure/sim/probe steps sends the whole phase approval to rpg-planner")
    if not analysis.planner_ok:
        raise Refusal("planner-path", "; ".join(analysis.refusals))
    paths = pytest_paths(analysis)
    if paths is None or not all(inside(p, roots) for p in paths):
        raise Refusal("roots", "the wrapper's test paths are not all readable and inside the granted roots")
    start = now or datetime.now(timezone.utc)
    expires = start + timedelta(hours=min(hours, cfg.max_standing_hours))
    standing_id = "s" + secrets.token_hex(4)
    with ledger.locked(root, wait):
        ext.standing_table(root).upsert({
            "standing_id": standing_id, "approver_role": approver.role, "approver_instance": approver.instance,
            "wrapper_sha": approve.sha256_file(wrapper), "roots": ",".join(roots), "run_id": run_id, "phase": phase,
            "granted_at": start.strftime(_FMT), "expires_at": expires.strftime(_FMT), "revoked_at": "-",
        })
    return standing_id


def revoke(root: Path, standing_id: str, now: datetime | None = None, wait: float = ledger.LOCK_WAIT_SECONDS) -> bool:
    """Revoke."""
    stamp = (now or datetime.now(timezone.utc)).strftime(_FMT)
    with ledger.locked(root, wait):
        table = ext.standing_table(root)
        row = table.get(standing_id)
        if row is None:
            return False
        table.upsert({**row, "revoked_at": stamp})
    return True


def claim(root: Path, job_id: str, roster: Roster, cfg: Config, repo_root: Path, now: datetime | None = None,  # noqa: PLR0913 - claim takes the roster, config and clock as explicit seams
          wait: float = ledger.LOCK_WAIT_SECONDS) -> approve.Approval:
    """Approve an asked job under a live standing approval, or refuse (it then goes through normal approval)."""
    when = now or datetime.now(timezone.utc)
    row = ledger.get(root, job_id)
    if row is None or len(row) != ledger.COLUMNS:
        raise Refusal("ledger", f"no well-formed job {job_id}")
    kit = Path(row[approve.KIT_COL])
    text = approve._kit_text(str(kit))  # noqa: SLF001
    if text is None:
        raise Refusal("ledger", f"kit is gone: {kit}")
    sha = approve.sha256_file(kit)
    analysis = classify.analyze(text, cfg, repo_root)
    if analysis.rpg_only or not analysis.planner_ok:
        raise Refusal("standing", "this kit is not planner-path; it goes through normal approval")
    paths = pytest_paths(analysis)
    for srow in ext.standing_table(root).rows():
        expires = _parse(srow["expires_at"])
        if srow["wrapper_sha"] != sha or srow["revoked_at"] != "-" or expires is None or expires <= when:
            continue
        roots = srow["roots"].split(",")
        if paths is None or not all(inside(p, roots) for p in paths):
            raise Refusal("roots", "a test path of the kit is outside the standing roots, or cannot be read")
        approver = Approver(srow["approver_role"], srow["approver_instance"], "planner", _domain_of(roster, srow["approver_role"]))
        return approve.approve(root, job_id, approver, roster, cfg, repo_root, standing_id=srow["standing_id"], wait=wait, now=when)
    raise Refusal("standing", "no live standing approval matches this kit (none, expired, or revoked)")


def _domain_of(roster: Roster, role: str) -> str:
    found = roster.role(role)
    return found.domain if found else ""
