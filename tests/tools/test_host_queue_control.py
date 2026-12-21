"""Withdraw a queued job and move one ahead of another: who may, when, the audit row, and the race with a claim."""

from __future__ import annotations

import shutil
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests.tools.host_queue_support import REPO, add_row, make_root, row_of, write_kit
from tools.sessions import roster as roster_mod
from tools.sessions.host_queue import cli, control, ext, ledger
from tools.sessions.host_queue.identity import Approver, Refusal

ROSTER = roster_mod.load_roster(REPO)
ASKER = "agent-working-implementer-u24"
AW_PLANNER = Approver("agent-working-planner-u24", "agent-working-planner-u24", "planner", "agent-working")
RPG = Approver("rpg-planner", "rpg-planner", "planner", "rpg")
TESTING = Approver("testing-planner", "testing-planner", "planner", "testing")
ASKER_APPROVER = Approver(ASKER, ASKER, "implementer", "agent-working")
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def _root(tmp: Path, statuses: dict[str, str]) -> Path:
    root = make_root(tmp)
    kit = write_kit(tmp, "kit.sh")
    for job_id, status in statuses.items():
        add_row(root, job_id, ASKER, kit, status=status)
    return root


def _audit_rows(root: Path) -> list[dict[str, str]]:
    return list(ext.audit_table(root).rows())


@pytest.mark.parametrize("who", [ASKER_APPROVER, AW_PLANNER, RPG])
def test_the_asker_its_domain_planner_and_rpg_planner_may_withdraw(tmp_path: Path, who: Approver) -> None:
    """The asker, its domain planner and rpg-planner may withdraw an approved job; one audit row is written."""
    root = _root(tmp_path, {"q1": "approved"})
    control.withdraw(root, "q1", who, ROSTER, "no longer needed", now=NOW, wait=1)
    row = row_of(root, "q1")
    assert row[6] == "stopped" and "withdrawn by" in row[9] and "no longer needed" in row[9]
    audit = _audit_rows(root)
    assert len(audit) == 1 and audit[0]["action"] == "withdraw" and audit[0]["actor_instance"] == who.instance
    assert audit[0]["reason"] == "no longer needed" and audit[0]["job_id"] == "q1"


def test_another_domains_planner_may_not_withdraw(tmp_path: Path) -> None:
    """Another domain's planner may not withdraw, and nothing is written."""
    root = _root(tmp_path, {"q1": "approved"})
    with pytest.raises(Refusal):
        control.withdraw(root, "q1", TESTING, ROSTER, "x", now=NOW, wait=1)
    assert row_of(root, "q1")[6] == "approved" and _audit_rows(root) == []


@pytest.mark.parametrize("status", ["running", "ended", "stopped"])
def test_a_job_past_asked_or_approved_cannot_be_withdrawn(tmp_path: Path, status: str) -> None:
    """A claimed, ended or stopped job cannot be withdrawn: there is no cancel of a running job in v5."""
    root = _root(tmp_path, {"q1": status})
    with pytest.raises(Refusal):
        control.withdraw(root, "q1", RPG, ROSTER, "x", now=NOW, wait=1)
    assert row_of(root, "q1")[6] == status and _audit_rows(root) == []


def test_a_withdraw_needs_a_reason(tmp_path: Path) -> None:
    """A blank reason is refused before anything is written."""
    root = _root(tmp_path, {"q1": "approved"})
    with pytest.raises(Refusal):
        control.withdraw(root, "q1", RPG, ROSTER, "  ", now=NOW, wait=1)
    assert row_of(root, "q1")[6] == "approved"


def test_a_missing_job_is_refused(tmp_path: Path) -> None:
    """A job id that is not in the ledger is refused."""
    root = _root(tmp_path, {"q1": "approved"})
    with pytest.raises(Refusal):
        control.withdraw(root, "q9", RPG, ROSTER, "x", now=NOW, wait=1)


def test_move_before_changes_the_order_and_logs_it(tmp_path: Path) -> None:
    """rpg-planner moves q3 ahead of q1; only the order changes, and an audit row names both jobs."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved", "q3": "approved"})
    before = {j: row_of(root, j) for j in ("q1", "q2", "q3")}
    control.move_before(root, "q3", "q1", RPG, "unblocks the measurement run", now=NOW, wait=1)
    assert [r[0] for r in ledger.rows(root)] == ["q3", "q1", "q2"]
    assert {j: row_of(root, j) for j in before} == before
    audit = _audit_rows(root)
    assert len(audit) == 1 and (audit[0]["action"], audit[0]["job_id"], audit[0]["other_id"]) == ("move-before", "q3", "q1")


def test_only_rpg_planner_may_move_a_job(tmp_path: Path) -> None:
    """A domain planner may not reorder the queue."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved"})
    with pytest.raises(Refusal):
        control.move_before(root, "q2", "q1", AW_PLANNER, "x", now=NOW, wait=1)
    assert [r[0] for r in ledger.rows(root)] == ["q1", "q2"] and _audit_rows(root) == []


@pytest.mark.parametrize("statuses", [{"q1": "running", "q2": "approved"}, {"q1": "approved", "q2": "asked"}])
def test_only_two_approved_unclaimed_jobs_can_be_reordered(tmp_path: Path, statuses: dict[str, str]) -> None:
    """A running or merely asked job cannot be part of a reorder."""
    root = _root(tmp_path, statuses)
    with pytest.raises(Refusal):
        control.move_before(root, "q2", "q1", RPG, "x", now=NOW, wait=1)
    assert [r[0] for r in ledger.rows(root)] == ["q1", "q2"]


def test_moving_a_job_that_already_runs_first_is_refused(tmp_path: Path) -> None:
    """A move that would change nothing is refused and not logged."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved"})
    with pytest.raises(Refusal):
        control.move_before(root, "q1", "q2", RPG, "x", now=NOW, wait=1)
    assert _audit_rows(root) == []


def test_the_audit_row_is_written_before_the_ledger_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """If the ledger write fails, the audit row already exists: a failed action leaves a trace, never a silent change."""
    root = _root(tmp_path, {"q1": "approved"})

    def boom(*_a: object, **_k: object) -> None:
        raise ledger.LedgerError("disk full")

    monkeypatch.setattr(ledger, "set_columns_unlocked", boom)
    with pytest.raises(ledger.LedgerError):
        control.withdraw(root, "q1", RPG, ROSTER, "x", now=NOW, wait=1)
    assert len(_audit_rows(root)) == 1 and row_of(root, "q1")[6] == "approved"


def test_a_withdraw_racing_a_claim_has_exactly_one_winner(tmp_path: Path) -> None:
    """The claim and the withdraw both take the queue lock: the job ends running (withdraw refused) or stopped (claim lost), never both."""
    for attempt in range(8):
        attempt_dir = tmp_path / f"r{attempt}"
        attempt_dir.mkdir()
        root = _root(attempt_dir, {"q1": "approved"})
        outcome: list[str] = []

        def claim() -> None:
            with ledger.locked(root, 5):
                if row_of(root, "q1")[6] == "approved":
                    ledger.set_columns_unlocked(root, "q1", {ledger.STATUS_COL: "running"})
                    outcome.append("claimed")

        def withdraw() -> None:
            try:
                control.withdraw(root, "q1", RPG, ROSTER, "race", now=NOW, wait=5)
                outcome.append("withdrawn")
            except Refusal:
                outcome.append("refused")

        threads = [threading.Thread(target=claim), threading.Thread(target=withdraw)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        final = row_of(root, "q1")[6]
        assert (final == "running" and "refused" in outcome and "withdrawn" not in outcome) or (
            final == "stopped" and "withdrawn" in outcome and "claimed" not in outcome), (final, outcome)



# --- the commands seats type: cli.main with a fixed approver ---------------------------------------------------------

def _cli(monkeypatch: pytest.MonkeyPatch, root: Path, who: Approver, *argv: str) -> int:
    monkeypatch.setattr(cli, "resolve_approver", lambda *_a, **_k: who)
    return cli.main(["--root", str(root), *argv])


def test_cli_withdraw_stops_an_approved_job(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """`withdraw q1 --reason ...` exits 0, says who withdrew it, and the job is stopped."""
    root = _root(tmp_path, {"q1": "approved"})
    assert _cli(monkeypatch, root, AW_PLANNER, "withdraw", "q1", "--reason", "superseded by q2") == 0
    assert "withdrawn q1 by agent-working-planner-u24" in capsys.readouterr().out
    assert row_of(root, "q1")[6] == "stopped" and len(_audit_rows(root)) == 1


def test_cli_withdraw_without_a_reason_is_rejected_and_changes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing --reason is a usage error (argparse exit 2) and the job stays approved."""
    root = _root(tmp_path, {"q1": "approved"})
    with pytest.raises(SystemExit) as stop:
        _cli(monkeypatch, root, AW_PLANNER, "withdraw", "q1")
    assert stop.value.code == 2 and row_of(root, "q1")[6] == "approved"


def test_cli_withdraw_by_the_wrong_planner_prints_refused_and_exits_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """A refusal prints REFUSED on stderr, exits 2, and writes nothing."""
    root = _root(tmp_path, {"q1": "approved"})
    assert _cli(monkeypatch, root, TESTING, "withdraw", "q1", "--reason", "x") == 2
    assert "REFUSED" in capsys.readouterr().err and row_of(root, "q1")[6] == "approved" and _audit_rows(root) == []


def test_cli_before_moves_a_job_ahead(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """`before q2 --before q1 --reason ...` by rpg-planner exits 0 and reorders the ledger."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved"})
    assert _cli(monkeypatch, root, RPG, "before", "q2", "--before", "q1", "--reason", "short job") == 0
    assert "moved q2 before q1 by rpg-planner" in capsys.readouterr().out
    assert [r[0] for r in ledger.rows(root)] == ["q2", "q1"]


def test_cli_before_without_a_reason_is_rejected_and_by_a_domain_planner_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing --reason is a usage error; a domain planner's move is refused; the order is unchanged both times."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved"})
    with pytest.raises(SystemExit) as stop:
        _cli(monkeypatch, root, RPG, "before", "q2", "--before", "q1")
    assert stop.value.code == 2
    assert _cli(monkeypatch, root, AW_PLANNER, "before", "q2", "--before", "q1", "--reason", "x") == 2
    assert [r[0] for r in ledger.rows(root)] == ["q1", "q2"]


# --- rpg-planner's conditions on the controls (sign-off, 12-20) ------------------------------------------------------

def test_a_withdrawn_row_stays_in_the_ledger_and_the_runner_skips_it(tmp_path: Path) -> None:
    """(a) The line keeps its id, so history and the q-number sequence stay intact; the runner's pick (first "approved" line) skips it."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved"})
    control.withdraw(root, "q1", RPG, ROSTER, "stale", now=NOW, wait=1)
    assert [r[0] for r in ledger.rows(root)] == ["q1", "q2"]
    pick = subprocess.run(["awk", "-F", "\t", '$7 == "approved" { print $1; exit }', str(root / ledger.LEDGER)], capture_output=True, text=True, check=True)
    assert pick.stdout.strip() == "q2"


@pytest.mark.skipif(shutil.which("flock") is None, reason="v5 needs flock")
def test_host_wait_returns_stopped_for_a_withdrawn_job(tmp_path: Path) -> None:
    """A seat waiting on a withdrawn job gets rc 1 (stopped) at once, not a full max-wait."""
    root = _root(tmp_path, {"q1": "approved"})
    control.withdraw(root, "q1", RPG, ROSTER, "stale", now=NOW, wait=1)
    res = subprocess.run(["bash", str(root / "host_wait.sh"), "q1", "5"], capture_output=True, text=True, check=False, timeout=30)
    assert res.returncode == 1 and "withdrawn by rpg-planner: stale" in res.stdout


def test_rpg_planner_can_withdraw_an_asked_row_that_was_never_approved(tmp_path: Path) -> None:
    """(c) A stale ask with no approval (approved column "-") is withdrawn by rpg-planner, whoever asked."""
    root = _root(tmp_path, {"q1": "asked"})
    assert row_of(root, "q1")[11] == "-"
    control.withdraw(root, "q1", RPG, ROSTER, "stale ask, superseded", now=NOW, wait=1)
    row = row_of(root, "q1")
    assert row[6] == "stopped" and "stale ask, superseded" in row[9]


def test_the_move_audit_row_carries_the_pair_a_priority_runner_must_honour(tmp_path: Path) -> None:
    """(b) An audited `before` is an exception that wins over a priority sort for that pair; the audit row is its record."""
    root = _root(tmp_path, {"q1": "approved", "q2": "approved"})
    control.move_before(root, "q2", "q1", RPG, "short job", now=NOW, wait=1)
    row = _audit_rows(root)[0]
    assert (row["action"], row["job_id"], row["other_id"], row["actor_role"], row["reason"]) == ("move-before", "q2", "q1", "rpg-planner", "short job")
