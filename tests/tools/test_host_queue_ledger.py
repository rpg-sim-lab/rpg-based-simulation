"""The Python ledger writer against the vendored bash writer: same lock, same format, only columns 7 and 12."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from pathlib import Path

import pytest

from tests.tools.host_queue_support import (
    HQ_REPO,
    add_row,
    bash,
    have_flock,
    make_root,
    row_of,
    write_kit,
)
from tools.sessions.host_queue import ledger


def _fixture(tmp: Path) -> Path:
    root = make_root(tmp)
    kit = write_kit(tmp, "kit.sh")
    add_row(root, "q1", "seat-a", kit, "asked")
    add_row(root, "q2", "seat-b", kit, "ended", {8: "0", 9: "-", 12: "-"})
    add_row(root, "q3", "seat-c", kit, "asked", {6: "A_WANT=1 B_WANT=2"})
    return root


def test_python_write_equals_bash_write_byte_for_byte(tmp_path: Path) -> None:
    """Python write equals bash write byte for byte."""
    py_root, sh_root = _fixture(tmp_path / "py"), _fixture(tmp_path / "sh")
    ledger.set_columns(py_root, "q1", {7: "approved", 12: "2026-12-20T01:02:03Z"})
    res = bash(sh_root, 'hq_set_unlocked q1 7 approved 12 "2026-12-20T01:02:03Z"')
    assert res.returncode == 0, res.stderr
    py_text = (py_root / ledger.LEDGER).read_text(encoding="utf-8").replace(str(tmp_path / "py"), "R")
    sh_text = (sh_root / ledger.LEDGER).read_text(encoding="utf-8").replace(str(tmp_path / "sh"), "R")
    assert py_text == sh_text


def test_untouched_rows_and_header_are_byte_identical(tmp_path: Path) -> None:
    """Untouched rows and header are byte identical."""
    root = _fixture(tmp_path)
    before = (root / ledger.LEDGER).read_bytes().split(b"\n")
    ledger.set_columns(root, "q1", {7: "approved"})
    after = (root / ledger.LEDGER).read_bytes().split(b"\n")
    assert after[0] == before[0] and after[2:] == before[2:] and after[1] != before[1]
    assert all(len(r) == ledger.COLUMNS for r in ledger.rows(root))
    assert not [p for p in root.iterdir() if ".tmp." in p.name or ".pytmp." in p.name]


@pytest.mark.parametrize("value, expected", [("", "-"), ("a\tb\nc", "a b c")])
def test_value_rules_match_hq_set(tmp_path: Path, value: str, expected: str) -> None:
    """Value rules match hq set."""
    root = _fixture(tmp_path)
    ledger.set_columns(root, "q1", {12: value})
    assert row_of(root, "q1")[11] == expected


def test_only_status_last_and_approved_columns_are_writable(tmp_path: Path) -> None:
    """Only the status, last and approved columns are writable (last: the withdraw note)."""
    with pytest.raises(ledger.LedgerError):
        ledger.set_columns(_fixture(tmp_path), "q1", {3: "x"})


def test_it_never_creates_a_row(tmp_path: Path) -> None:
    """It never creates a row."""
    root = _fixture(tmp_path)
    assert ledger.set_columns(root, "q99", {7: "approved"}) is False
    assert len(ledger.rows(root)) == 3


def test_a_stale_bash_tmp_file_is_ignored(tmp_path: Path) -> None:
    """A stale bash tmp file is ignored."""
    root = _fixture(tmp_path)
    (root / "host_queue.tsv.tmp.4242").write_text("junk", encoding="utf-8")
    ledger.set_columns(root, "q1", {7: "approved"})
    assert row_of(root, "q1")[6] == "approved"


@pytest.mark.skipif(not have_flock(), reason="flock is not installed")
def test_python_waits_for_a_bash_held_lock_then_fails_writing_nothing(tmp_path: Path) -> None:
    """Python waits for a bash held lock then fails writing nothing."""
    root = _fixture(tmp_path)
    before = (root / ledger.LEDGER).read_bytes()
    holder = subprocess.Popen(["bash", "-c", f'exec 9>>"{root}/host_queue.lock"; flock 9; echo held; sleep 5'], stdout=subprocess.PIPE, text=True)
    assert holder.stdout is not None
    assert holder.stdout.readline().strip() == "held"
    try:
        started = time.monotonic()
        with pytest.raises(ledger.LockTimeout):
            ledger.set_columns(root, "q1", {7: "approved"}, wait=0.5)
        assert time.monotonic() - started >= 0.5
        assert (root / ledger.LEDGER).read_bytes() == before
    finally:
        holder.kill()


@pytest.mark.skipif(not have_flock(), reason="flock is not installed")
def test_bash_gets_rc_75_while_python_holds_the_lock(tmp_path: Path) -> None:
    """Bash gets rc 75 while python holds the lock."""
    root = _fixture(tmp_path)
    short = (root / "host_queue_common.sh").read_text(encoding="utf-8").replace("flock -w 60", "flock -w 1")
    (root / "common_short.sh").write_text(short, encoding="utf-8")
    with ledger.locked(root):
        res = subprocess.run(["bash", "-c", f'. "{root}/common_short.sh"; hq_locked true'], capture_output=True, text=True, check=False)
    assert res.returncode == 75


def test_killing_the_writer_between_temp_write_and_replace_leaves_the_ledger_intact(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Killing the writer between temp write and replace leaves the ledger intact."""
    root = _fixture(tmp_path)
    before = (root / ledger.LEDGER).read_bytes()
    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        ledger.set_columns(root, "q1", {7: "approved"})
    assert (root / ledger.LEDGER).read_bytes() == before


@pytest.mark.skipif(not have_flock(), reason="flock is not installed (CI must have it)")
def test_race_python_approvals_against_bash_claims_and_asks(tmp_path: Path) -> None:
    """20 rounds: 8 Python approvals race bash claim writes (the runner's own hq_locked + hq_set_unlocked) and host_ask.sh appends."""
    if not HQ_REPO.is_dir():
        pytest.skip("host_ask.sh checks heads in a host-path repo that is absent on this machine")
    head = subprocess.run(["git", "-C", str(HQ_REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    for _ in range(20):
        ids = []
        for i in range(8):
            out = subprocess.run([str(root / "host_ask.sh"), str(kit), head], env={**os.environ, "SEAT": f"seat-{i}"}, capture_output=True, text=True, check=True)
            ids.append(out.stdout.strip())
        errs: list[BaseException] = []

        def py(job: str) -> None:
            """Py."""
            try:
                ledger.set_columns(root, job, {7: "approved", 12: "2026-12-20T00:00:00Z"})
            except BaseException as exc:  # noqa: BLE001
                errs.append(exc)

        threads = [threading.Thread(target=py, args=(j,)) for j in ids[:4]]
        extra = subprocess.Popen(["bash", "-c", f'. "{root}/host_queue_common.sh"; for j in {" ".join(ids[4:])}; do hq_locked hq_set_unlocked $j 7 running 13 now; done'])
        asker = subprocess.Popen([str(root / "host_ask.sh"), str(kit), head], env={**os.environ, "SEAT": "late"}, stdout=subprocess.DEVNULL)
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert extra.wait() == 0 and asker.wait() == 0 and not errs
        assert [row_of(root, j)[6] for j in ids] == ["approved"] * 4 + ["running"] * 4
    rows = ledger.rows(root)
    assert all(len(r) == ledger.COLUMNS for r in rows)
    assert len({r[0] for r in rows}) == len(rows) == 8 * 20 + 20
    assert not [p for p in root.iterdir() if ".tmp." in p.name or ".pytmp." in p.name]
