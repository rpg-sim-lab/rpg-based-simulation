"""The viewer worker's Godot command (TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS).

The engine, the virtual screen and ``systemd-run`` are stubs: CI has no Godot.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "tools/sessions/worker_godot.sh"
STUBS = {
    "systemd-run": 'printf "%s " "$@" >> "RAN"; echo >> "RAN"; case "$*" in *--import*) exit IMPORT_RC;; esac; exit 100',
    "Xvfb": 'echo $$ > "RAN.screen"; echo 7 >&3; exec 3>&-; exec sleep 30',
    "godot": "exit 0",
}


@pytest.fixture
def worker(tmp_path):
    """Runs the script by its path on a worktree with an empty Godot project; gives the run, its calls and its root."""
    tree, root, ran = tmp_path / "wt", tmp_path / "pt", tmp_path / "ran"
    (tree / "viewer").mkdir(parents=True)
    (tree / "viewer" / "project.godot").touch()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    def run(*args: str, import_rc: int = 0, where: Path = tree, **changes: str) -> subprocess.CompletedProcess[str]:
        for name, body in STUBS.items():
            text = body.replace("IMPORT_RC", str(import_rc)).replace("RAN", str(ran))
            (bin_dir / name).write_text(f"#!/usr/bin/env bash\n{text}\n", encoding="utf-8")
            (bin_dir / name).chmod(0o755)
        env = {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "GODOT": str(bin_dir / "godot"),
               "XVFB": str(bin_dir / "Xvfb"), "WORKER_TEST_TMP": str(root), "HOME": str(tmp_path)}
        return subprocess.run([str(SCRIPT), str(where), *args], env={**env, **changes}, capture_output=True, text=True,
                              timeout=30)

    return run, ran, root


@pytest.mark.parametrize(("args", "words"), [
    (("test",), ["GdUnitCmdTool.gd", "-a res://test "]),
    (("test", "res://test/map/clock_test.gd"), ["-a res://test/map/clock_test.gd "]),
    (("run", "res://tools/picture.gd", "day", "3"), ["-s res://tools/picture.gd -- day 3 "]),
])
def test_it_imports_then_runs_capped_and_cleans_up(worker, args, words):
    run, ran, root = worker
    done = run(*args)
    first, second = ran.read_text(encoding="utf-8").splitlines()
    assert done.returncode == 100  # the engine's own rc
    assert "--import" in first
    assert all("MemoryMax=3G" in line and "MemorySwapMax=0" in line for line in (first, second))
    assert all(word in second for word in words)
    assert [p.name for p in root.iterdir()] == ["worker_godot.lock"]


def test_a_failed_import_runs_nothing_more(worker):
    run, ran, _ = worker
    assert run("test", import_rc=3).returncode == 1
    assert len(ran.read_text(encoding="utf-8").splitlines()) == 1


@pytest.mark.parametrize(("args", "changes"), [
    ((), {}), (("edit",), {}), (("test", "res://tools"), {}), (("test", "res://test/../tools/x.gd"), {}),
    (("test", "res://test", "res://test"), {}), (("test", "--script"), {}), (("run",), {}), (("run", "res://test/x.gd"), {}),
    (("run", "/tmp/x.gd"), {}), (("run", "res://tools/../x.gd"), {}), (("run", "res://tools/x.gd", "--path"), {}),
    (("test",), {"GODOT": ""}), (("test",), {"XVFB": "/none"}), (("test",), {"WORKER_TEST_TMP": ""}),
    (("test",), {"where": Path("/")}),
])
def test_it_refuses_and_runs_nothing(worker, args, changes):
    run, ran, _ = worker
    done = run(*args, **changes)
    assert done.returncode == 2 and "REFUSED" in done.stdout and not ran.exists()


def test_a_second_run_at_the_same_time_is_refused_as_busy(worker):
    run, ran, root = worker
    root.mkdir()
    holder = subprocess.Popen(["flock", str(root / "worker_godot.lock"), "-c", "echo held; exec sleep 30"],
                              stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout is not None and holder.stdout.readline() == "held\n"
        done = run("test")
    finally:
        holder.terminate()
        holder.wait()
    assert done.returncode == 2 and "another worker check holds" in done.stdout and not ran.exists()
