"""Host queue v6 (TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT): lane order and aging, cancel, caps, stale asks,
no host path, the SHA table. The runner tests drive the real v6 host_runner.sh on a scratch root (marker file), one cap 'minute'
being one second; none touches the live queue."""

from __future__ import annotations

import dataclasses
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.tools.host_queue_support import (
    CFG,
    GOOD_KIT,
    REPO,
    add_caps,
    add_row,
    ext_of,
    have_flock,
    head_sha,
    make_root,
    make_root_v6,
    queue_job,
    row_of,
    runner_env,
    start_runner,
    wait_status,
    write_kit,
)
from tools.sessions import roster as roster_mod
from tools.sessions.host_queue import approve, control, ext, install, ledger, prune
from tools.sessions.host_queue.identity import Approver, Refusal

ROSTER = roster_mod.load_roster(REPO)
ASKER = "agent-working-implementer-u24"
OTHER_SEAT = "testing-implementer"
AW_PLANNER = Approver("agent-working-planner-u24", "agent-working-planner-u24", "planner", "agent-working")
TESTING_PLANNER = Approver("testing-planner", "testing-planner", "planner", "testing")
RPG = Approver("rpg-planner", "rpg-planner", "planner", "rpg")
ASKER_APPROVER = Approver(ASKER, ASKER, "implementer", "agent-working")
OTHER_APPROVER = Approver(OTHER_SEAT, OTHER_SEAT, "implementer", "testing")
NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
STAMP = "%Y-%m-%dT%H:%M:%SZ"
V6 = install.V6_DIR

needs_bash = pytest.mark.skipif(not have_flock(), reason="flock is needed by the queue scripts")


def _scope_listed(pattern: str) -> str:
    return subprocess.run(["systemctl", "--user", "list-units", "--type=scope", "--no-legend", pattern], capture_output=True, text=True, timeout=20, check=False).stdout.strip()


def _systemd_scope_works() -> bool:
    """True only when a user scope started from inside another scope starts and is listed, and a scope's MemoryMax kills what
    allocates past it: what the nested-scope and OOM tests need (a runner can accept `systemd-run` and do neither)."""
    scope = ["systemd-run", "--user", "--scope", "--quiet", "--collect"]
    unit = f"hqprobe-{os.getpid()}"
    cap = ["-p", "MemoryMax=64M", "-p", "MemorySwapMax=0"]
    try:
        hog = subprocess.run([*scope, *cap, "python3", "-c", "b'a' * (200 * 1024 * 1024)"], capture_output=True, timeout=30, check=False)
        if hog.returncode in (0, 1):  # ran to the end (no limit applied) or systemd-run itself failed
            return False
        proc = subprocess.Popen([*scope, "setsid", "-w", *scope, f"--unit={unit}", "sleep", "4"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    try:
        time.sleep(1.5)
        return bool(_scope_listed(f"{unit}*"))
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        subprocess.run(["systemctl", "--user", "stop", f"{unit}.scope"], capture_output=True, timeout=20, check=False)
        proc.kill()
        proc.wait()


needs_scope = pytest.mark.skipif(not _systemd_scope_works(), reason="a nested user scope is not listed by systemctl or a scope's MemoryMax is not enforced")

#: Read at import, when the probe runs and before conftest.py gives every tools test a tmp XDG_RUNTIME_DIR.
_REAL_RUNTIME_DIR = os.environ.get("XDG_RUNTIME_DIR")


@pytest.fixture
def real_runtime_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    """`systemd-run --user` finds the user manager through XDG_RUNTIME_DIR where DBUS_SESSION_BUS_ADDRESS is unset (CI), so the
    tests that open scopes get the real one back; their queue root is a scratch one."""
    if _REAL_RUNTIME_DIR:
        monkeypatch.setenv("XDG_RUNTIME_DIR", _REAL_RUNTIME_DIR)


def _sleep_marker(seconds: int, case: int = 0) -> str:
    """A `sleep` duration no other test case, xdist worker or session uses, so `pgrep -f` sees only this case's process.
    The zero-padded pid makes no marker a prefix of another."""
    return f"{seconds}.{os.getpid():07d}{case}"


def _sleeps_left(marker: str) -> int:
    """pgrep's return code for a live `sleep <marker>`: 1 when none is left."""
    return subprocess.run(["pgrep", "-f", f"sleep {re.escape(marker)}"], capture_output=True, check=False).returncode


def _finish(proc: object, seconds: float = 60.0) -> None:
    proc.wait(timeout=seconds)  # type: ignore[attr-defined]


# ---- AC5, AC5c: the vendored table, modes, no host path -------------------------------------------------------------------
def test_v6_sha_table_verifies_and_a_changed_byte_is_refused(tmp_path: Path) -> None:
    """AC5: the v6 table matches the files; one changed byte is refused."""
    install.verify_vendored(V6)
    assert set(install.read_table(V6)) == set(install.REQUIRED_V6)
    copy = tmp_path / "v6"
    shutil.copytree(V6, copy)
    with (copy / "host_ask.sh").open("ab") as fh:
        fh.write(b"# x\n")
    with pytest.raises(install.InstallError, match="host_ask.sh differs"):
        install.verify_vendored(copy)


def test_v6_scripts_are_executable_in_git() -> None:
    """AC5c: every v6 .sh is mode 100755 in the index (v5's rpg_light.sh was 100644, so a direct call gave rc 126)."""
    out = subprocess.run(["git", "ls-files", "-s", "tools/sessions/host_queue/v6"], cwd=REPO, capture_output=True, text=True, check=True).stdout
    modes = {line.split("\t")[1].rsplit("/", 1)[1]: line.split()[0] for line in out.splitlines()}
    assert {n for n, m in modes.items() if n.endswith(".sh") and m != "100755"} == set()
    assert "rpg_light.sh" in modes


def test_no_v6_file_names_a_host_path() -> None:
    """AC5c: no host path in any v6 file; the repo comes from HOST_QUEUE_REPO."""
    hits = [f"{p.name}:{i}" for p in V6.iterdir() if p.is_file() for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if re.search(r"/(mnt|home|Users)/", line)]
    assert hits == []


@needs_bash
def test_runner_refuses_when_the_repo_env_is_unset(tmp_path: Path) -> None:
    """AC5c: the runner stops with a clear message when HOST_QUEUE_REPO is unset; it never falls back to a path."""
    root = make_root_v6(tmp_path)
    env = runner_env()
    env.pop("HOST_QUEUE_REPO")
    done = subprocess.run(["bash", str(root / "host_runner.sh"), "--drain"], env=env, capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 2 and "HOST_QUEUE_REPO is not set" in done.stderr


@needs_bash
def test_drain_is_refused_on_a_root_without_the_scratch_marker(tmp_path: Path) -> None:
    """The test-only switches work only where `install --scratch` wrote the marker."""
    root = tmp_path / "live-like"
    install.install(root, directory=V6, cfg=CFG)
    done = subprocess.run(["bash", str(root / "host_runner.sh"), "--drain"], env=runner_env(), capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 2 and "scratch root" in done.stderr


def test_env_file_follows_the_config_and_verify_sees_drift(tmp_path: Path) -> None:
    """The installed env file is what host_queue.yaml says; an edited value is reported."""
    root = tmp_path / "q"
    install.install(root, directory=V6, cfg=CFG)
    assert install.verify_env(root, CFG)
    assert "HQ_KILL_GRACE_SECONDS=120" in (root / install.ENV_FILE).read_text(encoding="utf-8")
    assert not install.verify_env(root, dataclasses.replace(CFG, kill_grace_seconds=5))


# ---- AC5: v5 rows still read -----------------------------------------------------------------------------------------------
def test_v5_rows_read_unchanged_by_v6_code(tmp_path: Path) -> None:
    """AC5: a v5 ledger (every v5 status, 14 columns, no caps or ext rows) is read, approved and withdrawn by v6 code."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    for job_id, status in (("q1", "ended"), ("q2", "stopped"), ("q3", "running"), ("q4", "approved"), ("q5", "asked")):
        add_row(root, job_id, ASKER, kit, status=status, extra={11: NOW.strftime(STAMP)})
    assert [r[6] for r in ledger.rows(root)] == ["ended", "stopped", "running", "approved", "asked"]
    control.withdraw(root, "q5", AW_PLANNER, ROSTER, "v5 row", now=NOW, wait=1)
    assert row_of(root, "q5")[6] == "stopped"
    assert approve.measure_active(root, CFG, REPO, ROSTER, skip="") == "q3"  # running without an ext row counts as measure


# ---- AC3: caps at approval -------------------------------------------------------------------------------------------------
def _asked(tmp: Path, asked_at: datetime = NOW, seat: str = ASKER, kit_text: str = GOOD_KIT) -> Path:
    root = make_root(tmp)
    add_row(root, "q1", seat, write_kit(tmp, "kit.sh", kit_text), extra={11: asked_at.strftime(STAMP)})
    return root


def _approve(root: Path, who: Approver, **kw: int) -> approve.Approval:
    return approve.approve(root, "q1", who, ROSTER, CFG, REPO, wait=1, now=NOW, **kw)


def test_rpg_planner_approval_needs_both_caps(tmp_path: Path) -> None:
    """AC3: no silent default for rpg-planner; a missing cap is refused and the job stays asked."""
    root = _asked(tmp_path)
    with pytest.raises(Refusal, match="no default cap"):
        _approve(root, RPG)
    with pytest.raises(Refusal, match="no default cap"):
        _approve(root, RPG, cap_minutes=60)
    assert row_of(root, "q1")[6] == "asked" and ext.caps_table(root).get("q1") is None


def test_rpg_planner_caps_are_written_with_a_lane_and_refused_above_the_ceiling(tmp_path: Path) -> None:
    """A long measure cap is a long-lane row; above 1440 min or 7168 MB is refused with the ceiling in the message."""
    root = _asked(tmp_path)
    for kw in ({"cap_minutes": 1441, "cap_mem_mb": 6144}, {"cap_minutes": 480, "cap_mem_mb": 7169}):
        with pytest.raises(Refusal, match="above the ceiling"):
            _approve(root, RPG, **kw)
    _approve(root, RPG, cap_minutes=480, cap_mem_mb=6144)
    caps = ext.caps_table(root).get("q1")
    assert caps is not None and (caps["minutes"], caps["memory_mb"], caps["lane"], caps["set_by"]) == ("480", "6144", "long", "rpg-planner")
    assert row_of(root, "q1")[6] == "approved"


def test_planner_path_defaults_to_60_min_2g_and_may_ask_for_less(tmp_path: Path) -> None:
    """The planner path keeps 60 min / 2G; a smaller cap of 15 min or less is the short lane; a bigger one is refused."""
    root = _asked(tmp_path)
    with pytest.raises(Refusal, match="above the ceiling"):
        _approve(root, AW_PLANNER, cap_minutes=61)
    _approve(root, AW_PLANNER)
    caps = ext.caps_table(root).get("q1")
    assert caps is not None and (caps["minutes"], caps["memory_mb"], caps["lane"]) == ("60", "2048", "long")
    other = _asked(tmp_path / "b")
    _approve(other, AW_PLANNER, cap_minutes=10, cap_mem_mb=1024)
    caps = ext.caps_table(other).get("q1")
    assert caps is not None and caps["lane"] == "short"


@needs_bash
def test_host_approve_script_requires_and_writes_the_cap(tmp_path: Path) -> None:
    """The bash approve path (rpg-planner) refuses without a cap and writes the row before the status."""
    root = make_root_v6(tmp_path)
    add_row(root, "q1", ASKER, write_kit(tmp_path, "kit.sh"), extra={5: "a" * 40})
    env = runner_env(SEAT="rpg-planner")
    def run(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["bash", str(root / "host_approve.sh"), *args], env=env, capture_output=True, text=True, check=False, timeout=30)
    assert "a cap is required" in run("q1").stderr
    assert "above the ceiling" in run("q1", "--cap-minutes", "99999", "--cap-mem-mb", "100").stderr
    assert row_of(root, "q1")[6] == "asked"
    done = run("q1", "--cap-minutes", "10", "--cap-mem-mb", "256")
    assert done.returncode == 0 and "cap=10min/256MB" in done.stdout
    assert row_of(root, "q1")[6] == "approved" and ext.caps_table(root).get("q1")["lane"] == "short"  # type: ignore[index]


# ---- AC5b: stale asks ------------------------------------------------------------------------------------------------------
def _measure_asker_root(tmp: Path, asked_at: datetime, status: str = "asked") -> Path:
    """q9: an rpg seat's row (counts as measure-active); q1: a plain job of the agent-working seat."""
    root = make_root(tmp)
    kit = write_kit(tmp, "kit.sh")
    add_row(root, "q9", "rpg-implementer", kit, status=status, extra={11: asked_at.strftime(STAMP)})
    add_row(root, "q1", ASKER, kit, extra={11: NOW.strftime(STAMP)})
    return root


def test_a_stale_asked_measure_row_expires_and_stops_blocking(tmp_path: Path) -> None:
    """AC5b: an `asked` row past the age is marked expired (typed status, audit row naming the seat); a plain job then approves."""
    root = _measure_asker_root(tmp_path, NOW - timedelta(hours=24, minutes=1))
    approve.approve(root, "q1", AW_PLANNER, ROSTER, CFG, REPO, wait=1, now=NOW)
    assert row_of(root, "q1")[6] == "approved"
    q9 = row_of(root, "q9")
    assert q9[6] == "expired" and "rpg-implementer" in q9[9]
    audit = [r for r in ext.audit_table(root).rows() if r["action"] == "expire"]
    assert len(audit) == 1 and audit[0]["job_id"] == "q9" and "rpg-implementer" in audit[0]["reason"]


def test_an_ask_23h59m_old_stays_asked_and_still_blocks(tmp_path: Path) -> None:
    """rpg-planner's boundary test: 23 h 59 min is not stale."""
    root = _measure_asker_root(tmp_path, NOW - timedelta(hours=23, minutes=59))
    with pytest.raises(Refusal, match="measure-active"):
        approve.approve(root, "q1", AW_PLANNER, ROSTER, CFG, REPO, wait=1, now=NOW)
    assert row_of(root, "q9")[6] == "asked"


@pytest.mark.parametrize("status", ["approved", "running"])
def test_approved_and_running_rows_never_expire_and_still_block(tmp_path: Path, status: str) -> None:
    """AC5b: only `asked` rows expire; an old approved or running row keeps blocking a plain job."""
    root = _measure_asker_root(tmp_path, NOW - timedelta(days=9), status=status)
    with pytest.raises(Refusal, match="measure-active"):
        approve.approve(root, "q1", AW_PLANNER, ROSTER, CFG, REPO, wait=1, now=NOW)
    assert row_of(root, "q9")[6] == status


# ---- AC2: cancel -----------------------------------------------------------------------------------------------------------
def _running(tmp: Path, approver: Approver = AW_PLANNER) -> Path:
    root = make_root(tmp)
    add_row(root, "q1", ASKER, write_kit(tmp, "kit.sh"), status="running", extra={13: NOW.strftime(STAMP)})
    ext.ext_table(root).upsert({"id": "q1", "class": "heavy", "approver_role": approver.role, "approver_instance": approver.instance,
                                "approval_path": "planner", "approved_sha": "-", "ticket": "-"})
    return root


@pytest.mark.parametrize("who", [ASKER_APPROVER, AW_PLANNER, RPG])
def test_the_asker_the_approving_planner_and_rpg_planner_may_cancel_a_running_job(tmp_path: Path, who: Approver) -> None:
    """AC2: each allowed role writes the cancel flag (who, reason, time) and one audit row; the row stays running."""
    root = _running(tmp_path)
    assert control.cancel(root, "q1", who, ROSTER, "runaway", now=NOW, wait=1) == "requested"
    assert row_of(root, "q1")[6] == "running"
    who_, reason, at = (root / "host_runs" / "q1" / "cancel").read_text(encoding="utf-8").rstrip("\n").split("\t")
    assert (who_, reason, at) == (who.instance, "runaway", NOW.strftime(STAMP))
    audit = [r for r in ext.audit_table(root).rows() if r["action"] == "cancel-request"]
    assert len(audit) == 1 and audit[0]["actor_instance"] == who.instance and audit[0]["reason"] == "runaway"


@pytest.mark.parametrize("who", [OTHER_APPROVER, TESTING_PLANNER])
def test_any_other_role_is_refused_and_nothing_is_written(tmp_path: Path, who: Approver) -> None:
    """AC2: a seat that is not the asker, and a planner that is not the approver, may not cancel."""
    root = _running(tmp_path)
    with pytest.raises(Refusal, match="neither the asker"):
        control.cancel(root, "q1", who, ROSTER, "x", now=NOW, wait=1)
    assert not (root / "host_runs" / "q1" / "cancel").exists() and not [r for r in ext.audit_table(root).rows() if r["action"] in ("cancel", "cancel-request")]


def test_cancel_needs_a_reason_and_a_finished_job_is_never_relabelled(tmp_path: Path) -> None:
    """A blank reason is refused; a job that already ended is refused (a natural finish beats a late cancel)."""
    root = _running(tmp_path)
    with pytest.raises(Refusal, match="needs a reason"):
        control.cancel(root, "q1", RPG, ROSTER, " ", now=NOW, wait=1)
    ledger.set_columns(root, "q1", {ledger.STATUS_COL: "ended"})
    with pytest.raises(Refusal, match="nothing to cancel"):
        control.cancel(root, "q1", RPG, ROSTER, "late", now=NOW, wait=1)
    assert row_of(root, "q1")[6] == "ended" and not (root / "host_runs" / "q1" / "cancel").exists()


@pytest.mark.parametrize("status", ["asked", "approved"])
def test_cancel_of_a_waiting_job_is_a_withdraw(tmp_path: Path, status: str) -> None:
    """AC2: cancel on a job that is waiting behaves like withdraw (same rules, same audit)."""
    root = make_root(tmp_path)
    add_row(root, "q1", ASKER, write_kit(tmp_path, "kit.sh"), status=status)
    with pytest.raises(Refusal, match="neither the asker"):
        control.cancel(root, "q1", TESTING_PLANNER, ROSTER, "x", now=NOW, wait=1)
    assert control.cancel(root, "q1", AW_PLANNER, ROSTER, "not needed", now=NOW, wait=1) == "withdrawn"
    assert row_of(root, "q1")[6] == "stopped" and "withdrawn by" in row_of(root, "q1")[9]


def test_revert_statuses_turns_v6_words_into_stopped_for_v5(tmp_path: Path) -> None:
    """The revert step: rpg-planner only; each v6 word becomes `stopped` with the old word kept in column 10; one audit row each."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    for job_id, status in (("q1", "cancelled"), ("q2", "timed_out"), ("q3", "oom_killed"), ("q4", "expired"), ("q5", "ended")):
        add_row(root, job_id, ASKER, kit, status=status, extra={10: "why"})
    with pytest.raises(Refusal, match="only rpg-planner"):
        control.revert_statuses(root, AW_PLANNER, now=NOW, wait=1)
    assert control.revert_statuses(root, RPG, now=NOW, wait=1) == ["q1", "q2", "q3", "q4"]
    assert [r[6] for r in ledger.rows(root)] == ["stopped"] * 4 + ["ended"] and row_of(root, "q2")[9] == "timed_out: why"
    assert len([r for r in ext.audit_table(root).rows() if r["action"] == "revert-status"]) == 4


def test_prune_covers_the_v6_closed_statuses_and_drops_the_caps_row(tmp_path: Path) -> None:
    """The caps row is retained until prune removes it with the job's run folder."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    add_row(root, "q1", ASKER, kit, status="timed_out", extra={14: "2026-11-01T00:00:00Z"})
    (root / "host_runs" / "q1").mkdir(parents=True)
    (root / "host_runs" / "q1" / "console.log").write_text("x", encoding="utf-8")
    ext.ext_table(root).upsert({"id": "q1", "class": "heavy", "ticket": "TCK-X"})
    add_caps(root, "q1", 10)
    cfg = dataclasses.replace(CFG, prune_owner_ref="1")
    picked, _ = prune.plan(root, cfg, lambda t: True, lambda j: False, now=NOW)
    assert [c.job_id for c in picked] == ["q1"]
    prune.apply(root, cfg, picked, now=NOW)
    assert ext.caps_table(root).get("q1") is None and ext_of(root, "q1")["pruned_at"] != "-"


# ---- AC1, AC3: the runner --------------------------------------------------------------------------------------------------
def _order_kit(order_log: Path, name: str) -> str:
    return f"echo {name} >> {order_log}"


@needs_bash
def test_a_short_job_starts_ahead_of_a_waiting_long_job(tmp_path: Path) -> None:
    """AC1: lane order. A short job approved after a long one still starts first."""
    root = make_root_v6(tmp_path)
    log = tmp_path / "order.log"
    queue_job(root, tmp_path, "q1", _order_kit(log, "long"), minutes=60)
    queue_job(root, tmp_path, "q2", _order_kit(log, "short"), minutes=10)
    _finish(start_runner(root))
    assert log.read_text(encoding="utf-8").split() == ["short", "long"]
    assert [row_of(root, j)[6] for j in ("q1", "q2")] == ["ended", "ended"]


@needs_bash
def test_a_long_job_starts_after_at_most_two_shorts(tmp_path: Path) -> None:
    """AC1: aging. One long job and three shorts: the long job starts third, so it waits for two shorts only."""
    root = make_root_v6(tmp_path)
    log = tmp_path / "order.log"
    queue_job(root, tmp_path, "q1", _order_kit(log, "L"), minutes=60)
    for n, name in ((2, "S1"), (3, "S2"), (4, "S3")):
        queue_job(root, tmp_path, f"q{n}", _order_kit(log, name), minutes=5)
    _finish(start_runner(root))
    assert log.read_text(encoding="utf-8").split() == ["S1", "S2", "L", "S3"]


@needs_bash
def test_a_job_with_no_cap_row_is_refused_by_the_runner(tmp_path: Path) -> None:
    """AC3: an approved job with no cap is stopped at its claim, and never started."""
    root = make_root_v6(tmp_path)
    marker = tmp_path / "ran"
    kit = write_kit(tmp_path, "kit.sh", f"#!/usr/bin/env bash\ntouch {marker}\necho done\n")
    add_row(root, "q1", ASKER, kit, status="approved", extra={5: runner_head(), 12: "2026-12-22T00:00:00Z"})
    _finish(start_runner(root))
    row = row_of(root, "q1")
    assert row[6] == "stopped" and "no cap declared" in row[9] and not marker.exists()


def runner_head() -> str:
    from tests.tools.host_queue_support import head_sha
    return head_sha()


@needs_bash
def test_the_cap_clock_starts_at_launch_not_at_claim(tmp_path: Path) -> None:
    """rpg-planner: a gate wait of 3 s before launch must not use up a 2 s cap."""
    root = make_root_v6(tmp_path)
    queue_job(root, tmp_path, "q1", "sleep 1", minutes=2)
    _finish(start_runner(root, HQ_TEST_PRELAUNCH_SLEEP="3"))
    assert row_of(root, "q1")[6] == "ended" and row_of(root, "q1")[7] == "0"


@needs_bash
def test_a_job_past_its_time_cap_is_timed_out_and_its_exit_trap_runs(tmp_path: Path) -> None:
    """AC3 + B2: timeout sends TERM, the kit's EXIT trap runs, and the row says timed_out with the cap in it."""
    marker = _sleep_marker(3061)
    root = make_root_v6(tmp_path)
    trap = tmp_path / "trap_ran"
    queue_job(root, tmp_path, "q1", f"trap 'touch {trap}' EXIT\nsleep {marker} &\nwait", minutes=2)
    _finish(start_runner(root))
    row = row_of(root, "q1")
    assert row[6] == "timed_out" and "time cap 2 min" in row[9]
    assert trap.exists()
    assert _sleeps_left(marker) == 1


@needs_bash
def test_cancel_kills_the_session_runs_the_exit_trap_and_records_who_why_when(tmp_path: Path) -> None:
    """AC2 + B2: a cancel ends the job by session; the EXIT trap runs; the row says cancelled by whom, why, when; no process is left."""
    marker = _sleep_marker(3062)
    root = make_root_v6(tmp_path)
    started, trap = tmp_path / "started", tmp_path / "trap_ran"
    queue_job(root, tmp_path, "q1", f"trap 'touch {trap}' EXIT\ntouch {started}\nsleep {marker} &\nwait", minutes=600)
    proc = start_runner(root)
    wait_status(root, "q1", {"running"})
    deadline = time.monotonic() + 20
    while not started.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    control.cancel(root, "q1", RPG, ROSTER, "wrong kit", wait=5)
    _finish(proc)
    row = row_of(root, "q1")
    assert row[6] == "cancelled" and "cancelled by rpg-planner" in row[9] and "wrong kit" in row[9] and re.search(r"\d{4}-\d\d-\d\dT", row[9])
    assert trap.exists()
    assert _sleeps_left(marker) == 1


def _units(pattern: str) -> str:
    return subprocess.run(["systemctl", "--user", "list-units", "--type=scope", "--no-legend", pattern], capture_output=True, text=True, check=False).stdout.strip()


@needs_bash
@needs_scope
@pytest.mark.usefixtures("real_runtime_dir")
@pytest.mark.parametrize("how", ["cancel", "timeout"])
def test_a_scope_the_kit_opens_is_ended_with_the_job(tmp_path: Path, how: str) -> None:
    """B1: a kit's own `systemd-run --user --scope sleep` keeps the job's session, so the kill reaches it; no sleep and no scope is left."""
    marker = _sleep_marker(3063, case=1 if how == "cancel" else 2)
    root = make_root_v6(tmp_path)
    unit = f"hqtest-nested-{how}-{os.getpid()}"
    started = tmp_path / "started"
    body = f"touch {started}\nsystemd-run --user --scope --quiet --collect --unit={unit} sleep {marker} &\nwait"
    queue_job(root, tmp_path, "q1", body, minutes=600 if how == "cancel" else 4)
    proc = start_runner(root)
    wait_status(root, "q1", {"running"})
    if how == "cancel":
        deadline = time.monotonic() + 20
        while not _units(f"{unit}*") and time.monotonic() < deadline:
            time.sleep(0.2)
        assert _units(f"{unit}*"), "the nested scope never started"
        control.cancel(root, "q1", RPG, ROSTER, "nested", wait=5)
    _finish(proc)
    assert row_of(root, "q1")[6] == ("cancelled" if how == "cancel" else "timed_out")
    assert _sleeps_left(marker) == 1
    time.sleep(1)
    assert _units(f"{unit}*") == ""


@needs_bash
@needs_scope
@pytest.mark.usefixtures("real_runtime_dir")
def test_a_job_over_its_memory_cap_is_oom_killed(tmp_path: Path) -> None:
    """AC3: the outer scope's MemoryMax kills a job that allocates past its cap; the oom_kill count makes the row oom_killed."""
    root = make_root_v6(tmp_path)
    kit = write_kit(tmp_path, "kit.sh", "#!/usr/bin/env bash\npython3 -c \"x = b'a' * (400 * 1024 * 1024); import time; time.sleep(30)\" || exit 7\necho done\n")
    from tests.tools.host_queue_support import head_sha
    add_row(root, "q1", ASKER, kit, status="approved", extra={5: head_sha(), 12: "2026-12-22T00:00:00Z"})
    add_caps(root, "q1", 10, mem_mb=100)
    proc = start_runner(root, HQ_NO_SCOPE="0", HQ_CAP_UNIT_SECONDS="60")
    _finish(proc, 90)
    row = row_of(root, "q1")
    assert row[6] == "oom_killed" and "memory cap 100 MB" in row[9], row


@needs_bash
@pytest.mark.parametrize("how", ["cancel", "timeout"])
def test_a_foreground_child_gets_the_term_so_the_exit_trap_runs_inside_the_grace(tmp_path: Path, how: str) -> None:
    """H1: the kit's work runs in the FOREGROUND (no `&`), so bash defers its EXIT trap; the session-wide TERM ends the child and the trap runs."""
    marker = _sleep_marker(3064, case=1 if how == "cancel" else 2)
    root = make_root_v6(tmp_path)
    started, trap = tmp_path / "started", tmp_path / "trap_ran"
    queue_job(root, tmp_path, "q1", f"trap 'touch {trap}' EXIT\ntouch {started}\nsleep {marker}", minutes=600 if how == "cancel" else 3)
    proc = start_runner(root)
    wait_status(root, "q1", {"running"})
    if how == "cancel":
        deadline = time.monotonic() + 20
        while not started.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        control.cancel(root, "q1", RPG, ROSTER, "foreground", wait=5)
    t0 = time.monotonic()
    _finish(proc)
    assert row_of(root, "q1")[6] == ("cancelled" if how == "cancel" else "timed_out")
    assert trap.exists() and time.monotonic() - t0 < 30
    assert _sleeps_left(marker) == 1


@needs_bash
def test_a_kit_that_exits_124_by_itself_is_stopped_not_timed_out(tmp_path: Path) -> None:
    """M1: timed_out comes only from the runner's own deadline marker."""
    root = make_root_v6(tmp_path)
    queue_job(root, tmp_path, "q1", "echo exiting\nexit 124", minutes=600)
    _finish(start_runner(root))
    assert row_of(root, "q1")[6] == "stopped" and row_of(root, "q1")[7] == "124"


def test_install_scratch_is_refused_on_the_live_root(tmp_path: Path) -> None:
    """L1: the marker that lets the runner skip the host gate never goes onto the live root."""
    live = tmp_path / "live"
    with pytest.raises(install.InstallError, match="live queue root"):
        install.install(live, directory=install.V6_DIR, cfg=CFG, scratch=True, live_roots=(live,))
    assert not (live / install.SCRATCH_MARKER).exists()


def test_install_scratch_is_refused_on_a_root_that_already_holds_a_live_ledger(tmp_path: Path) -> None:
    """L1 (follow-up i): a root with a ledger and no scratch marker is live whatever the env says."""
    root = tmp_path / "queue"
    install.install(root, directory=install.V6_DIR, cfg=CFG)
    (root / "host_queue.tsv").write_text("#id\n", encoding="utf-8")
    with pytest.raises(install.InstallError, match="live root"):
        install.install(root, force=True, directory=install.V6_DIR, cfg=CFG, scratch=True)
    assert not (root / install.SCRATCH_MARKER).exists()


def test_a_second_cap_row_for_one_job_is_refused(tmp_path: Path) -> None:
    """L4: the Python cap upsert refuses an existing row, as the bash one does."""
    root = _asked(tmp_path)
    ext.caps_table(root).upsert({"id": "q1", "minutes": "5", "memory_mb": "100", "lane": "short", "set_by": "x", "set_at": "t"})
    with pytest.raises(Refusal, match="already has a cap row"):
        _approve(root, RPG, cap_minutes=5, cap_mem_mb=100)
    assert row_of(root, "q1")[6] == "asked"


def test_the_light_gate_is_the_one_the_runner_sources() -> None:
    """AC4 (static part): v6 sources busy_gate_with_light_jobs.sh, byte-identical to v5's, and no longer ships the v4 gate."""
    runner = (V6 / "host_runner.sh").read_text(encoding="utf-8")
    assert '. "$here/busy_gate_with_light_jobs.sh"' in runner and "busy_gate.sh" not in runner.replace("busy_gate_with_light_jobs.sh", "")
    assert (V6 / "busy_gate_with_light_jobs.sh").read_bytes() == (install.V5_DIR / "busy_gate_with_light_jobs.sh").read_bytes()
    assert not (V6 / "busy_gate.sh").exists()


# ---- client scripts run only from an installed folder (TCK-20261223-HOST-QUEUE-ASKS-NO-RUNNER-READS-...) -------------------
@pytest.mark.parametrize(("script", "args"), [("host_ask.sh", ["kit", "head"]), ("host_wait.sh", ["q1"])])
def test_a_client_script_outside_an_installed_queue_stops_and_writes_nothing(tmp_path: Path, script: str, args: list[str]) -> None:
    """A client script outside an installed queue stops, names the installed one and writes nothing."""
    copy = tmp_path / "copy"
    shutil.copytree(V6, copy)
    before = sorted(p.name for p in copy.iterdir())
    env = runner_env(SEAT=ASKER, HOST_QUEUE_LIVE_LIB="/the/installed/queue", PATH=_no_runner_ps(tmp_path))
    res = subprocess.run([str(copy / script), *args], env=env, capture_output=True, text=True, check=False, timeout=30)
    assert res.returncode == 2 and res.stdout == ""
    assert "not an installed queue" in res.stderr and "/the/installed/queue" in res.stderr
    assert sorted(p.name for p in copy.iterdir()) == before


@needs_bash
def test_the_stop_names_the_folder_of_a_running_runner(tmp_path: Path) -> None:
    """The stop names the folder of a running runner."""
    res = subprocess.run([str(V6 / "host_ask.sh"), "kit", "head"], env=runner_env(SEAT=ASKER, PATH=_fake_ps(tmp_path, "bash /run/q/host_runner.sh --drain")),
                         capture_output=True, text=True, check=False, timeout=30)
    assert res.returncode == 2 and "installed queue: /run/q\n" in res.stderr


@needs_bash
def test_an_installed_queue_and_its_dry_run_queue_still_take_an_ask(tmp_path: Path) -> None:
    """An installed queue and its dry-run queue still take an ask."""
    root = make_root_v6(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    dry = root / "host_dry_runs" / "d1"
    dry.mkdir(parents=True)
    for extra, ledger_dir in (({}, root), ({"HOST_QUEUE_DIR": str(dry)}, dry)):
        res = subprocess.run([str(root / "host_ask.sh"), str(kit), head_sha()], env=runner_env(SEAT=ASKER, **extra), capture_output=True, text=True, check=False, timeout=30)
        assert res.returncode == 0, res.stderr
        assert row_of(ledger_dir, res.stdout.strip())[1] == ASKER


@needs_bash
@pytest.mark.parametrize(("status", "rc", "code", "shown"), [("stopped", "1", 1, True), ("ended", "dead", 4, True), ("ended", "0", 0, False)])
def test_host_wait_shows_the_log_end_of_a_job_that_failed(tmp_path: Path, status: str, rc: str, code: int, shown: bool) -> None:
    """A failed job's last 100 log lines go to stderr; stdout stays the ledger line; a job that passed shows no log."""
    root = make_root_v6(tmp_path)
    log = tmp_path / "console.log"
    log.write_text("".join(f"line {n}\n\n" for n in range(150)) + "FAILED tests/tools/test_a.py::test_b\n", encoding="utf-8")
    add_row(root, "q1", ASKER, write_kit(tmp_path, "kit.sh"), status, {8: rc, 9: str(log)})
    res = subprocess.run([str(root / "host_wait.sh"), "q1", "5"], env=runner_env(), capture_output=True, text=True, check=False, timeout=30)
    assert res.returncode == code and res.stdout.splitlines() == ["\t".join(row_of(root, "q1"))]
    lines = res.stderr.splitlines()
    assert (lines[-1:] == ["FAILED tests/tools/test_a.py::test_b"] and "line 51" in lines and "line 50" not in lines) if shown else lines == []


@needs_bash
@pytest.mark.parametrize(("seconds_left", "wanted", "told"), [
    (600, ["540"], True), (600, [], True), (-5, ["540"], True), (722, ["540"], True), (7200, ["1"], False), (None, ["1"], False)])
def test_host_wait_lets_a_worker_go_before_its_own_end(tmp_path: Path, seconds_left: int | None, wanted: list[str], told: bool) -> None:
    """12 minutes before its deadline a worker waits no longer and is told what to do; with more time left the wait is as asked."""
    root = make_root_v6(tmp_path)
    add_row(root, "q1", ASKER, write_kit(tmp_path, "kit.sh"), "approved")
    extra = {} if seconds_left is None else {"HEADLESS_DEADLINE": str(int(time.time()) + seconds_left)}
    begin = time.monotonic()
    res = subprocess.run([str(root / "host_wait.sh"), "q1", *wanted], env=runner_env(**extra), capture_output=True, text=True, check=False, timeout=30)
    assert res.returncode == 3 and res.stdout.splitlines() == ["\t".join(row_of(root, "q1"))] and time.monotonic() - begin < 10
    assert ("report waiting_host with --waiting-job q1" in res.stderr) is told


@needs_bash
def test_host_wait_shows_an_ended_job_also_when_the_worker_has_no_time_left(tmp_path: Path) -> None:
    """The result comes first."""
    root = make_root_v6(tmp_path)
    add_row(root, "q1", ASKER, write_kit(tmp_path, "kit.sh"), "ended", {8: "0"})
    res = subprocess.run([str(root / "host_wait.sh"), "q1", "540"], env=runner_env(HEADLESS_DEADLINE="1"), capture_output=True, text=True, check=False, timeout=30)
    assert res.returncode == 0 and "nearly up" not in res.stderr


def _fake_ps(tmp_path: Path, line: str) -> str:
    """A PATH whose `ps` prints only `line`, so the host's own runner does not decide the test."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    (bin_dir / "ps").write_text(f"#!/bin/sh\nprintf '%s\\n' '{line}'\n", encoding="utf-8")
    (bin_dir / "ps").chmod(0o755)
    return f"{bin_dir}{os.pathsep}{os.environ['PATH']}"


def _no_runner_ps(tmp_path: Path) -> str:
    return _fake_ps(tmp_path, "sleep 1")

