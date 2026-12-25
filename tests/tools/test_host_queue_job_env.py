"""What a host job inherits: an allow-listed environment, a set start folder, and the `job_env` record."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.tools.host_queue_support import (
    add_caps,
    add_row,
    head_sha,
    make_root_v6,
    queue_job,
    row_of,
    start_runner,
    write_kit,
)
from tests.tools.test_host_queue_v6 import needs_bash, needs_scope, real_runtime_dir  # noqa: F401 - the fixture is used by name

SEAT = "agent-working-implementer-u24"
DUMP = 'env -0 > "{out}"\npwd -P > "{out}.pwd"'


def _queue_with_env(root: Path, tmp: Path, job_id: str, body: str, envtext: str) -> None:
    """An approved job that was asked with `*_WANT` values."""
    kit = write_kit(tmp, f"kit_{job_id}.sh", "#!/usr/bin/env bash\n" + body + "\necho done\n")
    add_row(root, job_id, SEAT, kit, status="approved", extra={5: head_sha(), 6: envtext, 12: "2026-12-22T00:00:00Z"})
    add_caps(root, job_id, 600)


def _run(root: Path, **runner: str) -> None:
    proc = start_runner(root, **runner)
    assert proc.wait(timeout=90) == 0, (root / "runner.log").read_text(encoding="utf-8")


def _job_env_of(dump: Path) -> dict[str, str]:
    entries = dump.read_bytes().decode().split("\0")
    return dict(entry.split("=", 1) for entry in entries if entry)


@needs_bash
def test_only_allowed_names_and_asked_values_reach_the_job(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UV_CACHE_DIR", raising=False)
    root = make_root_v6(tmp_path)
    out = tmp_path / "env"
    _queue_with_env(root, tmp_path, "q1", DUMP.format(out=out), "X_WANT=abc")
    planted = {"SECRET_TOKEN": "s3cr3t", "SSH_AUTH_SOCK": "/tmp/agent", "CLAUDE_CODE_SESSION_ID": "abc123", "PYTHONPATH": "/tmp/pp", "OTHER_WANT": "nope"}
    _run(root, RPG_MEASURE_CACHE="/tmp/measure-cache", **planted)
    assert row_of(root, "q1")[6] == "ended", row_of(root, "q1")
    seen = _job_env_of(out)
    assert not set(planted) & set(seen), sorted(seen)
    for name in ("HOME", "PATH", "XDG_RUNTIME_DIR"):
        assert seen[name] == os.environ[name], name
    assert seen["RPG_MEASURE_CACHE"] == "/tmp/measure-cache"
    assert "UV_CACHE_DIR" not in seen
    assert seen["HEAD_WANT"] == head_sha() and seen["X_WANT"] == "abc"

    record = (root / "host_runs" / "q1" / "job_env").read_text(encoding="utf-8")
    folder, names = record.splitlines()
    assert folder == f"folder={(root / 'host_runs' / 'q1').resolve()}"
    assert {"HOME", "PATH", "RPG_MEASURE_CACHE", "HEAD_WANT", "X_WANT"} <= set(names.removeprefix("names=").split())
    assert not set(planted) & set(names.split())
    for value in (*planted.values(), "/tmp/measure-cache", head_sha()):
        assert value not in record, value
    assert os.environ["HOME"] not in names


@needs_bash
@pytest.mark.parametrize("asked", [False, True])
def test_the_job_starts_in_its_run_folder_or_in_tree_want(tmp_path: Path, asked: bool) -> None:
    root = make_root_v6(tmp_path)
    tree = tmp_path / "tree"
    tree.mkdir()
    out = tmp_path / "env"
    _queue_with_env(root, tmp_path, "q1", DUMP.format(out=out), f"TREE_WANT={tree}" if asked else "-")
    _run(root)
    assert row_of(root, "q1")[6] == "ended", row_of(root, "q1")
    expected = tree if asked else root / "host_runs" / "q1"
    assert Path(f"{out}.pwd").read_text(encoding="utf-8").strip() == str(expected.resolve())
    assert _job_env_of(out).get("TREE_WANT") == (str(tree) if asked else None)


@needs_bash
@pytest.mark.parametrize("bad", ["/nonexistent/tree-want", "relative/folder"])
def test_a_bad_tree_want_stops_the_job_and_the_queue_goes_on(tmp_path: Path, bad: str) -> None:
    root = make_root_v6(tmp_path)
    ran = tmp_path / "ran"
    _queue_with_env(root, tmp_path, "q1", f'touch "{ran}"', f"TREE_WANT={bad}")
    queue_job(root, tmp_path, "q2", "echo second", minutes=600)
    _run(root)
    row = row_of(root, "q1")
    assert row[6] == "stopped" and bad in row[9], row
    assert not ran.exists()
    assert row_of(root, "q2")[6] == "ended", row_of(root, "q2")


@needs_bash
def test_a_kit_that_prints_nothing_is_still_stopped(tmp_path: Path) -> None:
    root = make_root_v6(tmp_path)
    kit = write_kit(tmp_path, "quiet.sh", "#!/usr/bin/env bash\ntrue\n")
    add_row(root, "q1", SEAT, kit, status="approved", extra={5: head_sha(), 12: "2026-12-22T00:00:00Z"})
    add_caps(root, "q1", 600)
    _run(root)
    row = row_of(root, "q1")
    assert row[6] == "stopped" and row[9] == "rc 0 but the kit printed nothing", row


@needs_bash
@needs_scope
def test_systemd_run_works_with_the_short_environment(tmp_path: Path, real_runtime_dir: None) -> None:  # noqa: F811 - the imported fixture
    root = make_root_v6(tmp_path)
    queue_job(root, tmp_path, "q1", "cat /proc/self/cgroup", minutes=600)
    _run(root, HQ_NO_SCOPE="0", HQ_CAP_UNIT_SECONDS="60")
    row = row_of(root, "q1")
    assert row[6] == "ended" and row[7] == "0", row
    assert "hq-q1-" in (root / "host_runs" / "q1" / "console.log").read_text(encoding="utf-8")
