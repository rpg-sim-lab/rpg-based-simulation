"""Manual controls on a queued job: withdraw a not-yet-claimed job, and move a job ahead of another (logged exception).

Both run under the same flock the runner's `claim` takes, so a job is either claimed first (these refuse: it is running) or
withdrawn / moved first (claim then sees a status that is not "approved" or finds the order already changed). Every action
writes one audit row (who, when, why) before it changes the ledger; a person never edits `host_queue.tsv` by hand.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from tools.sessions.host_queue import ext, ledger
from tools.sessions.host_queue.approve import RPG_PLANNER, SEAT_COL, STATUS_COL
from tools.sessions.host_queue.identity import Approver, Refusal, role_for_instance
from tools.sessions.roster import Roster

_FMT = "%Y-%m-%dT%H:%M:%SZ"
MOVABLE = ("asked", "approved")


def _stamp(now: datetime | None) -> str:
    return (now or datetime.now(timezone.utc)).strftime(_FMT)


def _audit(root: Path, at: str, action: str, job_id: str, other_id: str, who: Approver, reason: str) -> None:  # noqa: PLR0913 - the audit row's columns
    table = ext.audit_table(root)
    event = f"{at}-{len(table.rows()) + 1}"
    table.upsert({"event": event, "at": at, "action": action, "job_id": job_id, "other_id": other_id,
                  "actor_role": who.role, "actor_instance": who.instance, "reason": reason})


def _require_reason(reason: str) -> str:
    if not reason.strip():
        raise Refusal("reason", "a withdraw or a priority move needs a reason; it is written to the audit record")
    return reason.strip()


def withdraw(root: Path, job_id: str, who: Approver, roster: Roster, reason: str, now: datetime | None = None,  # noqa: PLR0913 - one argument per fact the audit row records
             wait: float = ledger.LOCK_WAIT_SECONDS) -> None:
    """Stop a job that has not been claimed. Allowed to its asker, the asker's domain planner, and rpg-planner."""
    reason = _require_reason(reason)
    with ledger.locked(root, wait):
        row = ledger.get(root, job_id)
        if row is None or len(row) != ledger.COLUMNS:
            raise Refusal("ledger", f"no well-formed job {job_id}")
        if row[STATUS_COL] not in MOVABLE:
            raise Refusal("claimed", f"{job_id} is '{row[STATUS_COL]}'; only a job still asked or approved can be withdrawn")
        asker = role_for_instance(roster, row[SEAT_COL])
        is_asker = who.instance == row[SEAT_COL]
        is_domain_planner = who.function == "planner" and asker is not None and who.domain == asker.domain
        if not (is_asker or is_domain_planner or who.role == RPG_PLANNER):
            raise Refusal("approver", f"{who.role} is neither the asker of {job_id}, its domain planner, nor {RPG_PLANNER}")
        at = _stamp(now)
        _audit(root, at, "withdraw", job_id, "-", who, reason)
        ledger.set_columns_unlocked(root, job_id, {ledger.STATUS_COL: "stopped", ledger.LAST_COL: f"withdrawn by {who.instance}: {reason}"[:200]})


def move_before(root: Path, job_id: str, before_id: str, who: Approver, reason: str, now: datetime | None = None,  # noqa: PLR0913 - one argument per fact the audit row records
                wait: float = ledger.LOCK_WAIT_SECONDS) -> None:
    """Put `job_id` ahead of `before_id` in the run order. rpg-planner only (it decides exceptions to the order)."""
    reason = _require_reason(reason)
    if who.role != RPG_PLANNER:
        raise Refusal("approver", f"only {RPG_PLANNER} may move a job ahead of another; {who.role} asked")
    with ledger.locked(root, wait):
        first, other = ledger.get(root, job_id), ledger.get(root, before_id)
        if first is None or other is None:
            raise Refusal("ledger", "both jobs must exist")
        if first[STATUS_COL] != "approved" or other[STATUS_COL] != "approved":
            raise Refusal("order", "only two approved, unclaimed jobs can be reordered")
        order = [r[0] for r in ledger.rows(root)]
        if order.index(job_id) < order.index(before_id):
            raise Refusal("order", f"{job_id} already runs before {before_id}")
        _audit(root, _stamp(now), "move-before", job_id, before_id, who, reason)
        ledger.move_before_unlocked(root, job_id, before_id)
