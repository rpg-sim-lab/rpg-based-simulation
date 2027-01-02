"""The supervisor and the planner commands against a fake `claude` script; no real model is ever started
(TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE). The worker's limits are read from HEAD."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.agent_working_paths import STAGING_ARTIFACTS, TICKETS  # noqa: E402
from tools.sessions import headless_cli as hc  # noqa: E402
from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import headless_sandbox as sb  # noqa: E402
from tools.sessions import headless_supervisor as sup  # noqa: E402
from tools.sessions import headless_worker as hw  # noqa: E402
from tools.sessions import session_start_hook as hook  # noqa: E402
from tools.sessions import state as st  # noqa: E402

ROLE = "agent-working-implementer-u24"

FAKE_CLAUDE = '''#!{python}
import json, os, signal, subprocess, sys, time

def say(**event):
    print(json.dumps(event), flush=True)

mode = os.environ.get("FAKE_MODE", "ok")
if mode == "ignore-term":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
tools = ["Bash", "Read", "Edit", "Write"] + (["SendMessage"] if mode == "bad-tools" else [])
say(type="system", subtype="init", tools=tools, deadline=os.environ["HEADLESS_DEADLINE"])
if mode == "untrusted":
    print("Ignoring 49 permissions.allow entries: this workspace has not been trusted.", file=sys.stderr, flush=True)
if mode in ("ignore-term", "bad-tools", "hang", "untrusted"):
    time.sleep(40)
if mode == "leftover":
    subprocess.Popen(["sleep", "2"], start_new_session=True)
subprocess.run([sys.executable, {cli!r}, "report", "--status", "ok", "--command", "pytest: passed"], check=True,
               stdout=subprocess.DEVNULL)
say(type="result", subtype="success", is_error=False, total_cost_usd=0.01)
'''

_GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t"}


_REAL_CHECK = sb.check_sandbox


def _sandbox_usable() -> bool:
    try:
        _REAL_CHECK()
    except hr.RunRefused:
        return False
    return True


# Run by the fixtures here and by the detached supervisor: this host's tag, none of its real writable paths
# (they are outside tmp_path), and, where bubblewrap cannot run (CI), no confinement at all.
TEST_PATCHES = '''
import dataclasses
hr.host_tag = hw.host_tag = lambda *a, **k: "u24desktop"
_load = hw.load_limits
hw.load_limits = lambda *a, **k: dataclasses.replace(_load(*a, **k), sandbox=sb.HostPaths())
if not {usable}:
    sb.check_sandbox = lambda: None
    sb.sandbox_argv = lambda *a: []
'''

SHIM = '''import sys
sys.path.insert(0, {repo!r})
from tools.sessions import headless_runs as hr, headless_sandbox as sb, headless_worker as hw
from tools.sessions import headless_supervisor as sup
{patches}
sys.exit(sup.main())
'''


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A tmp worktree with a ticket and plan, its state root, a fake `claude` on PATH and short waits."""
    wt = tmp_path / "wt"
    for rel, text in ((TICKETS / "inprogress" / "TCK-1.md", "ticket"),
                      (STAGING_ARTIFACTS / "TCK-1" / "plan.md", "plan")):
        (wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (wt / rel).write_text(text, encoding="utf-8")
    for args in (["init", "-q", "-b", "topic"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
        subprocess.run(["git", *args], cwd=wt, check=True, capture_output=True, env={**os.environ, **_GIT_ENV})
    fake = wt / ".git" / "fakebin" / "claude"  # inside the worktree: the sandbox hides the rest of /tmp
    fake.parent.mkdir()
    fake.write_text(FAKE_CLAUDE.format(python=sys.executable, cli=str(Path(hc.__file__))), encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(sup, "POLL_S", 0.1)
    monkeypatch.setattr(hw, "LIMITS_REF", "HEAD")
    monkeypatch.setattr(hw, "KILL_AFTER_S", 1)
    monkeypatch.setattr(hr, "KILL_GRACE_S", 1)
    (tmp_path / "home").mkdir()
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    usable = _sandbox_usable()
    for module, name in ((hr, "host_tag"), (hw, "host_tag"), (hw, "load_limits"), (sb, "check_sandbox"),
                         (sb, "sandbox_argv")):
        monkeypatch.setattr(module, name, getattr(module, name))  # so the patches below are undone
    patches = TEST_PATCHES.format(usable=usable)
    exec(patches, {"hr": hr, "hw": hw, "sb": sb})  # noqa: S102 - our own fixed text
    shim = tmp_path / "supervisor_shim.py"
    shim.write_text(SHIM.format(repo=str(_REPO_ROOT), patches=patches), encoding="utf-8")
    monkeypatch.setattr(hc, "SUPERVISOR", shim)
    return wt, st.state_root(wt)


def _request(wt: Path, **kw) -> hr.RunRequest:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=wt, capture_output=True, text=True).stdout.strip()
    values = dict(run_id=f"r-{wt.parent.name}-{uuid.uuid4().hex[:8]}", ticket_id="TCK-1", role=ROLE, phase="build", step="do it",
                  planner="agent-working-planner-u24", session_id="00000000-0000-0000-0000-000000000000",
                  worktree=str(wt), branch="topic", base_sha=head, timeout_s=20, max_budget_usd=1.0)
    values.update(kw)
    return hr.RunRequest(**values)


def _claimed(world, **kw):
    wt, root = world
    return sup.claim_and_prepare(root, _request(wt, **kw), "HEAD", None)


def _run(world, **kw) -> hr.RunRecord:
    record, target = _claimed(world, **kw)
    sup.supervise(world[1], record, target, kw.get("timeout_s", 20))
    return hr.find_run(world[1], record.run_id)


def test_a_worker_that_reports_ok_ends_the_run_ok_with_its_files_in_the_run_folder(world):
    done = _run(world)
    assert (done.status, done.rc, done.reported_status, done.seat) == ("ok", 0, "ok", f"{ROLE}-3")
    assert done.commands == ["pytest: passed"] and done.changed_files == [] and done.head_sha == done.base_sha
    folder = hr.run_dir(world[1], "TCK-1", done.run_id)
    assert (folder / "pack" / "pack.md").is_file() and (folder / "gh").is_dir()
    assert list(json.loads((folder / "mcp.json").read_text())["mcpServers"]) == ["knowledge-search"]


def test_the_command_carries_every_limit_and_the_prompt_follows_p(world):
    record, target = _claimed(world)
    folder = hr.run_dir(world[1], "TCK-1", record.run_id)
    argv = hw.worker_argv(target, record, folder, _REPO_ROOT, 90)
    assert argv[:6] == ["timeout", "-k", "1", "90", "claude", "-p"] and "pack.md" in argv[6]
    assert "with the Read tool" in argv[6] and "one plain command per shell call" in argv[6]
    pairs = dict(zip(argv, argv[1:], strict=False))
    assert pairs["--permission-mode"] == "dontAsk" and pairs["--setting-sources"] == "user,project"
    assert pairs["--tools"] == "Bash,Read,Edit,Write" and pairs["--name"] == f"{ROLE}-3"
    assert argv.count("--model") == 1 and pairs["--model"] == "sonnet"
    assert "--strict-mcp-config" in argv and "bypassPermissions" not in " ".join(argv)


def test_a_tool_process_that_outlives_claude_keeps_the_run_open_until_it_ends(world, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "leftover")
    started = time.monotonic()
    done = _run(world)
    assert done.status == "ok" and time.monotonic() - started >= 1.5 and hr.marked_processes(done.run_id) == []


def test_a_worker_knows_when_it_will_be_ended(world):
    begin = int(time.time())
    done = _run(world, timeout_s=900)
    stream = hr.run_dir(world[1], "TCK-1", done.run_id) / "stream.jsonl"
    told = int(json.loads(stream.read_text(encoding="utf-8").splitlines()[0])["deadline"])
    assert begin + 900 <= told <= time.time() + 900


def test_a_worker_that_ignores_term_is_killed_at_the_deadline_and_is_stalled(world, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "ignore-term")
    done = _run(world, timeout_s=2)
    assert (done.status, done.timed_out) == ("stalled", True) and hr.marked_processes(done.run_id) == []


def test_a_tool_list_with_anything_else_fails_the_run_at_once(world, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "bad-tools")
    done = _run(world)
    assert done.status == "failed" and done.bad_tools == ["SendMessage"]


def test_reconcile_between_claim_and_spawn_leaves_the_run_open(world):
    record, _ = _claimed(world)
    hr.reconcile(world[1])
    assert hr.find_run(world[1], record.run_id).ended_at is None


def test_stop_before_spawn_starts_no_worker(world):
    record, target = _claimed(world)
    hr.request_stop(world[1], record.run_id)
    sup.supervise(world[1], record, target, 20)
    done = hr.find_run(world[1], record.run_id)
    folder = hr.run_dir(world[1], "TCK-1", record.run_id)
    assert done.status == "stopped" and done.child is None and not (folder / "stream.jsonl").exists()


def test_timeout_dead_with_claude_alive_is_still_ended_at_the_deadline(world, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "hang")
    watch = sup._watch

    def kill_timeout_first(root, record, child, folder, timeout_s):
        deadline = time.monotonic() + 10
        while not (folder / "stream.jsonl").stat().st_size and time.monotonic() < deadline:
            time.sleep(0.05)
        child.send_signal(signal.SIGKILL)
        return watch(root, record, child, folder, timeout_s)

    monkeypatch.setattr(sup, "_watch", kill_timeout_first)
    done = _run(world, timeout_s=2)
    assert done.ended_at and done.status in ("failed", "stalled") and hr.marked_processes(done.run_id) == []


def test_a_stop_after_the_environment_is_built_and_before_the_spawn_starts_no_worker(world, monkeypatch):
    built = hw.worker_argv

    def stop_then_build(target, record, folder, card_root, timeout_s):
        hr.request_stop(world[1], record.run_id)
        return built(target, record, folder, card_root, timeout_s)

    monkeypatch.setattr(hw, "worker_argv", stop_then_build)
    done = _run(world)
    assert done.status == "stopped" and done.child is None


def test_the_watcher_ends_the_processes_of_a_run_marked_stopped(world, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "hang")
    watch = sup._watch

    def mark_then_watch(root, record, child, folder, timeout_s):
        hr.update(root, record.run_id, stop_requested=True)  # no signal sent by the marker
        return watch(root, record, child, folder, timeout_s)

    monkeypatch.setattr(sup, "_watch", mark_then_watch)
    started = time.monotonic()
    done = _run(world, timeout_s=30)
    assert done.status == "stopped" and time.monotonic() - started < 15 and hr.marked_processes(done.run_id) == []


def test_an_unknown_planner_is_refused_before_anything_is_claimed(world):
    with pytest.raises(hr.RunRefused, match="unknown planner seat"):
        _claimed(world, planner="agent-working-planer-u24")
    assert hr.all_runs(world[1]) == []


def test_a_failure_after_the_claim_closes_the_run_as_failed(world, monkeypatch):
    def full_disk(*_):
        raise OSError("no space left")

    monkeypatch.setattr(hw, "write_run_files", full_disk)
    with pytest.raises(OSError, match="no space"):
        _claimed(world)
    (record,) = hr.all_runs(world[1])
    assert record.status == "failed" and record.ended_at


def test_an_untrusted_workspace_fails_the_run_at_once_with_claudes_message(world, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "untrusted")
    started = time.monotonic()
    done = _run(world, timeout_s=30)
    assert done.status == "failed" and "has not been trusted" in done.start_error
    assert time.monotonic() - started < 15 and "has not been trusted" in hr._planner_summary(done)


# ---- start checks and confinement ---------------------------------------------------------------------

def test_a_bubblewrap_that_cannot_start_refuses_before_any_claim(world, monkeypatch):
    broken = world[0] / ".git" / "fakebin" / "bwrap"
    broken.write_text("#!/bin/sh\necho 'no user namespaces' >&2\nexit 1\n", encoding="utf-8")
    broken.chmod(0o755)
    monkeypatch.setattr(sb, "check_sandbox", _REAL_CHECK)
    with pytest.raises(hr.RunRefused, match="bubblewrap.*no user namespaces"):
        _claimed(world)
    assert hr.all_runs(world[1]) == []


def test_a_role_that_does_not_accept_the_planner_is_refused(world):
    with pytest.raises(hr.RunRefused, match="does not accept dispatch from rpg-planner"):
        _claimed(world, planner="rpg-planner")
    assert hr.all_runs(world[1]) == []


def test_a_second_open_run_of_one_planner_is_refused(world, tmp_path):
    wt, _ = world
    second = tmp_path / "wt2"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "two", str(second)], cwd=wt, check=True)
    for rel in (TICKETS / "inprogress" / "TCK-2.md", STAGING_ARTIFACTS / "TCK-2" / "plan.md"):
        (second / rel).parent.mkdir(parents=True, exist_ok=True)
        (second / rel).write_text("x", encoding="utf-8")
    _claimed(world)
    with pytest.raises(hr.RunRefused, match="already has the open run"):
        _claimed(world, ticket_id="TCK-2", worktree=str(second))
    assert len(hr.all_runs(world[1])) == 1


def test_rpg_planner_may_have_two_open_runs_but_not_a_third(world, tmp_path):
    wt, root = world
    trees = {"TCK-1": wt}
    for n in (2, 3):
        trees[f"TCK-{n}"] = tree = tmp_path / f"wt{n}"
        subprocess.run(["git", "worktree", "add", "-q", "-b", f"topic{n}", str(tree)], cwd=wt, check=True)
        for rel in (TICKETS / "inprogress" / f"TCK-{n}.md", STAGING_ARTIFACTS / f"TCK-{n}" / "plan.md"):
            (tree / rel).parent.mkdir(parents=True, exist_ok=True)
            (tree / rel).write_text("x", encoding="utf-8")

    def start(ticket: str) -> hr.RunRecord:
        return _claimed(world, ticket_id=ticket, worktree=str(trees[ticket]), role="rpg-implementer", planner="rpg-planner")[0]

    assert start("TCK-1").seat != start("TCK-2").seat
    with pytest.raises(hr.RunRefused, match="the limit is 2 per planner"):
        start("TCK-3")
    assert len(hr.all_runs(root)) == 2


def test_the_claude_json_copy_is_private_and_gone_when_the_run_closes(world, tmp_path):
    (tmp_path / "home" / ".claude.json").write_text('{"k": 1}', encoding="utf-8")
    record, target = _claimed(world)
    folder = hr.run_dir(world[1], "TCK-1", record.run_id)
    assert (folder / "tmp").is_dir() and (folder / "claude.json").stat().st_mode & 0o777 == 0o600
    sup.supervise(world[1], record, target, 20)
    assert not (folder / "claude.json").exists()
    assert (tmp_path / "home" / ".claude.json").read_text() == '{"k": 1}'


# ---- the planner's commands -------------------------------------------------------------------------

@pytest.fixture
def cli(world, monkeypatch):
    wt, root = world
    monkeypatch.setattr(hc.st, "state_root", lambda *_: root)
    monkeypatch.setattr(hc, "preflight", lambda *a, **k: (True, []))
    monkeypatch.setattr(hc.he, "check_authority", lambda *_: "agent-working-planner-u24")  # tested in the end tests
    args = ["start", "--ticket", "TCK-1", "--role", ROLE, "--phase", "build", "--step", "do it", "--planner",
            "agent-working-planner-u24", "--worktree", str(wt), "--settings-ref", "HEAD"]
    yield args, root
    for record in hr.all_runs(root):  # nothing a test started is left behind
        hr.end_processes(record.run_id, 1)


def test_start_detaches_a_supervisor_and_wait_returns_zero(cli, capsys):
    args, root = cli
    assert hc.main(args) == 0
    (record,) = hr.all_runs(root)
    assert record.supervisor["pid"] != os.getpid()
    assert hc.main(["wait", record.run_id, "--poll", "0.2"]) == 0
    assert f"started {record.run_id} on {ROLE}-3" in capsys.readouterr().out


def test_a_supervisor_killed_right_after_spawn_leaves_an_orphan_that_stop_ends(cli, monkeypatch, capsys):
    args, root = cli
    monkeypatch.setenv("FAKE_MODE", "hang")
    assert hc.main(args) == 0
    (record,) = hr.all_runs(root)
    deadline = time.monotonic() + 15
    while not hr.marked_processes(record.run_id) and time.monotonic() < deadline:
        time.sleep(0.05)
    os.kill(record.supervisor["pid"], signal.SIGKILL)
    os.waitpid(record.supervisor["pid"], 0)
    assert hc.main(["runs"]) == 0 and "orphaned" in capsys.readouterr().out
    assert hc.main(["stop", record.run_id]) == 0
    assert hr.find_run(root, record.run_id).status == "stopped" and hr.marked_processes(record.run_id) == []
    assert hc.main(["wait", record.run_id]) == 1


def test_start_refuses_a_stale_worktree_and_a_second_run_and_wait_knows_no_run(cli, monkeypatch, capsys):
    args, root = cli
    monkeypatch.setattr(hc, "preflight", lambda *a, **k: (False, ["2 files behind", "refusing"]))
    assert hc.main(args) == 1 and "merge origin/main" in capsys.readouterr().err
    assert hc.main(["wait", "nothing"]) == 2 and hr.all_runs(root) == []


@pytest.mark.parametrize("name", ["missing.md", "a-folder", ""])
def test_start_refuses_a_rulings_path_that_is_no_file_before_any_run(
        cli: tuple[list[str], Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str], name: str) -> None:
    """A missing file, a folder and an empty value are refused before the worktree is touched."""
    args, root = cli
    (tmp_path / "a-folder").mkdir()
    monkeypatch.setattr(hc, "_ready_worktree", lambda a: pytest.fail("the worktree was made ready"))
    path = str(tmp_path / name) if name else ""
    assert hc.main([*args, "--rulings", path]) == 1
    assert f"rulings file {Path(path).resolve()}" in capsys.readouterr().err and hr.all_runs(root) == []


def test_start_with_a_rulings_file_runs(cli: tuple[list[str], Path], tmp_path: Path) -> None:
    """A real file reaches the pack; a start without the option is covered above."""
    args, root = cli
    (tmp_path / "rulings.md").write_text("ruled", encoding="utf-8")
    assert hc.main([*args, "--rulings", str(tmp_path / "rulings.md")]) == 0
    (record,) = hr.all_runs(root)
    assert hc.main(["wait", record.run_id, "--poll", "0.2"]) == 0
    assert "# Rulings\n\nruled" in (hr.run_dir(root, record.ticket_id, record.run_id) / "pack" / "pack.md").read_text()


@pytest.mark.parametrize("answer,code,why", [
    ('echo \'[{"number": 7}]\'', 0, ""),
    ("echo '[]'", 1, "has no open PR"),  # no PR, or a merged one: `--state open` lists neither
    ("echo 'no auth' >&2; exit 1", 1, "gh cannot list the PR"),
])
def test_a_fix_run_on_a_closed_ticket_needs_an_open_pr(cli, world, capsys, answer, code, why):
    args, root = cli
    wt = world[0]
    closed = wt / TICKETS / "done" / "TCK-1.md"
    closed.parent.mkdir(parents=True)
    (wt / TICKETS / "inprogress" / "TCK-1.md").rename(closed)
    gh = wt / ".git" / "fakebin" / "gh"
    gh.write_text(f'#!/usr/bin/env bash\ncase "$*" in *"--head topic --state open"*) {answer} ;; *) exit 9 ;; esac\n',
                  encoding="utf-8")
    gh.chmod(0o755)
    args[args.index("build")] = "fix"
    assert hc.main(args) == code
    assert why in capsys.readouterr().err
    assert len(hr.all_runs(root)) == (1 if code == 0 else 0)


def test_wait_returns_three_for_a_quiet_open_run(cli, monkeypatch):
    args, root = cli
    monkeypatch.setenv("FAKE_MODE", "hang")
    assert hc.main(args) == 0
    (record,) = hr.all_runs(root)
    monkeypatch.setattr(hr, "QUIET_AFTER_S", 0)
    assert hc.main(["wait", record.run_id, "--poll", "0.2"]) == 3
    assert hc.main(["stop", record.run_id]) == 0


def test_report_outside_a_worker_is_refused(world, monkeypatch, capsys):
    monkeypatch.delenv(hr.MARKER, raising=False)
    monkeypatch.chdir(world[0])
    assert hc.main(["report", "--status", "ok"]) == 1 and "names no run" in capsys.readouterr().err


def test_the_real_session_start_hook_binds_slot_three_without_a_writer_lease(world, monkeypatch):
    wt, root = world
    monkeypatch.setenv(hook.ISSUES_OFF_ENV, "off")
    slot = f"{ROLE}-3"
    text = hook.bind({"source": "startup", "session_id": "s", "cwd": str(wt)}, {"SESSION_ROLE": slot}, _REPO_ROOT, root)
    assert slot in text and st.read_instance(root, slot) is not None and st.read_lease(root, wt) is None
