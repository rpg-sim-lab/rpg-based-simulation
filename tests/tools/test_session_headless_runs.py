"""Run records of disposable headless workers: claim, reconcile, status rules, stream parsing and the start pack
(TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE). No worker is started here."""
from __future__ import annotations

import argparse
import dataclasses
import fnmatch
import json
import multiprocessing
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
import yaml

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools import search_shared  # noqa: E402
from tools.agent_working_paths import STAGING_ARTIFACTS, STORED_ARTIFACTS, TICKETS  # noqa: E402
from tools.sessions import headless_cli as hc  # noqa: E402
from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import headless_stream as hs  # noqa: E402
from tools.sessions import headless_worker as hw  # noqa: E402
from tools.sessions import seat_status  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions import status_lines as sl  # noqa: E402
from tools.sessions.roster import load_roster  # noqa: E402

ROLE = "agent-working-implementer-u24"
PLANNER = "agent-working-planner-u24"
_TAG = ""


@pytest.fixture(autouse=True)
def _own_run_ids(monkeypatch):
    """Run ids no other test can have: ``marked_processes`` scans the whole host for the id, and CI runs tests in parallel."""
    monkeypatch.setattr(sys.modules[__name__], "_TAG", uuid.uuid4().hex[:8])
    for module in (hr, hw):  # CI's hostname has no entry in limits.yaml
        monkeypatch.setattr(module, "host_tag", lambda *a, **k: "u24desktop")


def _rid(n: int = 1) -> str:
    return f"r{n}-{_TAG}"


def _request(n: int = 1, **kw) -> hr.RunRequest:
    values = dict(run_id=_rid(n), ticket_id=f"TCK-{n}", role=ROLE, phase="build", step="do it", planner=PLANNER,
                  session_id=f"s{n}", worktree=f"/wt/{n}", branch="b", base_sha="0" * 40, timeout_s=600,
                  max_budget_usd=1.0)
    values.update(kw)
    return hr.RunRequest(**values)


def _me() -> st.ProcessId:
    return st.process_identity(os.getpid())


def _claim(root: Path, n: int = 1, supervisor: st.ProcessId | None = None, **kw) -> hr.RunRecord:
    return hr.claim(root, _request(n, **kw), supervisor or _me(), 3, 3, 9)


def _dead() -> st.ProcessId:
    return st.ProcessId(pid=2 ** 22, start="1", cmdline="gone")


def _seat(root: Path, role: str) -> None:
    st.record_start(root, st.Binding(session_id=f"sid-{role}", role=role, source="startup", worktree="/w", branch="b",
                                     transcript_path="", process=None, manifest_digest="d", ts="2026-12-23T00:00:00Z"))


def _stream(root: Path, record: hr.RunRecord, *events: dict) -> Path:
    path = hr.run_dir(root, record.ticket_id, record.run_id) / "stream.jsonl"
    path.write_text("".join(json.dumps(e) + "\n" for e in events) + '{"type": "cut', encoding="utf-8")
    return path


INIT = {"type": "system", "subtype": "init", "tools": ["Bash", "Read", "Edit", "Write",
                                                       "mcp__knowledge-search__search_docs"]}
RESULT = {"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.5}


def _report(root: Path, record: hr.RunRecord, **payload) -> None:
    (hr.run_dir(root, record.ticket_id, record.run_id) / "report.json").write_text(json.dumps(payload), encoding="utf-8")


@pytest.fixture
def marked():
    """A live process that carries a run's marker, as a worker's tool process does."""
    started = []

    def start(run_id: str) -> subprocess.Popen:
        proc = subprocess.Popen(["sleep", "60"], env={**os.environ, hr.MARKER: run_id}, start_new_session=True)
        started.append(proc)
        deadline = time.monotonic() + 5
        while proc.pid not in hr.marked_processes(run_id) and time.monotonic() < deadline:
            time.sleep(0.05)
        return proc

    yield start
    for proc in started:
        proc.kill()
        proc.wait()


# ---- claim --------------------------------------------------------------------------------------

def test_claim_takes_the_highest_slot_and_never_slot_one(tmp_path):
    first, second = _claim(tmp_path, 1), _claim(tmp_path, 2)
    assert (first.seat, second.seat) == (f"{ROLE}-3", f"{ROLE}-2")
    assert first.host_lead == "lead-planner-u24" and first.ended_at is None
    with pytest.raises(hr.RunRefused, match="no free slot"):
        _claim(tmp_path, 3)


@pytest.mark.parametrize("kw,why", [({"ticket_id": "TCK-1"}, "already has the open run"),
                                    ({"worktree": "/wt/1"}, "is used by the open run")])
def test_claim_refuses_a_second_run_for_a_ticket_or_a_worktree(tmp_path, kw, why):
    _claim(tmp_path, 1)
    with pytest.raises(hr.RunRefused, match=why):
        _claim(tmp_path, 2, **kw)


def test_claim_refuses_at_the_host_limit_and_on_a_lease_held_by_another(tmp_path):
    _claim(tmp_path, 1)
    with pytest.raises(hr.RunRefused, match="open on this host"):
        hr.claim(tmp_path, _request(2), _me(), 3, 1, 9)
    st.take_lease(tmp_path, tmp_path / "leased", "someone-else", "sid", None)
    with pytest.raises(hr.RunRefused, match="writer lease"):
        _claim(tmp_path, 3, worktree=str((tmp_path / "leased").resolve()))


def test_a_slot_with_a_live_session_is_not_free(tmp_path):
    st.record_start(tmp_path, st.Binding(session_id="x", role=f"{ROLE}-3", source="startup", worktree="/w", branch="b",
                                         transcript_path="", process=_me(), manifest_digest="d",
                                         ts="2026-12-23T00:00:00Z"))
    assert _claim(tmp_path).seat == f"{ROLE}-2"


def _race(args) -> str:
    root, n = args
    try:
        hr.claim(Path(root), _request(n, ticket_id="TCK-same"), _me_of_parent(), 3, 3, 9)
    except hr.RunRefused:
        return "refused"
    return "claimed"


def _me_of_parent() -> st.ProcessId:
    return st.process_identity(os.getppid())


def test_two_concurrent_starts_for_one_ticket_give_one_run(tmp_path):
    with multiprocessing.get_context("fork").Pool(4) as pool:
        outcomes = pool.map(_race, [(str(tmp_path), n) for n in range(1, 5)])
    assert sorted(outcomes) == ["claimed", "refused", "refused", "refused"]


# ---- status rules and stream ---------------------------------------------------------------------

_DONE = dict(bad_tools=False, stop_requested=False, foreign_denial=False, rc=0, has_result=True, past_deadline=False,
             result_is_error=False, reported_status="ok")


@pytest.mark.parametrize("change,expected", [
    ({}, ("ok", False)),
    ({"reported_status": "waiting_host"}, ("waiting_host", False)),
    ({"reported_status": None}, ("failed", False)),
    ({"reported_status": "stopped"}, ("failed", False)),
    ({"result_is_error": True}, ("failed", False)),
    ({"has_result": False, "rc": 1}, ("failed", False)),
    ({"has_result": False, "rc": None}, ("died", False)),
    ({"has_result": False, "rc": None, "past_deadline": True}, ("stalled", True)),
    ({"rc": 124}, ("stalled", True)),
    ({"foreign_denial": True, "rc": 124}, ("blocked", False)),
    ({"stop_requested": True, "foreign_denial": True}, ("stopped", False)),
    ({"bad_tools": True, "stop_requested": True}, ("failed", False)),
])
def test_final_status_takes_the_first_rule_that_matches(change, expected):
    assert hs.final_status(hs.Outcome(**{**_DONE, **change})) == expected


def test_stream_gives_tools_cost_peak_context_and_denied_commands(tmp_path):
    events = [
        INIT,
        {"type": "assistant", "message": {"usage": {"input_tokens": 2, "cache_read_input_tokens": 100,
                                                    "cache_creation_input_tokens": 10},
                                          "content": [{"type": "tool_use", "id": "t1", "name": "Bash",
                                                       "input": {"command": "git push\norigin x"}}]}},
        {"type": "system", "subtype": "permission_denied", "tool_use_id": "t1", "tool_name": "Bash",
         "decision_reason": "nope", "decision_reason_type": "asyncAgent"},
        {**RESULT, "permission_denials": [{"tool_name": "Bash", "tool_use_id": "t1",
                                           "tool_input": {"command": "git push\norigin x"}}]},
    ]
    path = tmp_path / "s.jsonl"
    path.write_text("".join(json.dumps(e) + "\n" for e in events) + '{"cut', encoding="utf-8")
    got = hs.parse_stream(path)
    assert got.has_result and not got.result_is_error and got.cost_usd == 0.5 and got.peak_context_tokens == 112
    assert got.denials == (hs.Denial("Bash", "git push\norigin x", "nope", "asyncAgent"),)
    assert hs.extra_tools(got.tools) == []
    assert hs.extra_tools(["Bash", "SendMessage", "mcp__claude_ai_Claude_Docs__create"]) == [
        "SendMessage", "mcp__claude_ai_Claude_Docs__create"]


def _settings_deny() -> list[str]:
    path = _REPO_ROOT / hw.HEADLESS_DIR / f"{ROLE}.json"
    return json.loads(path.read_text(encoding="utf-8"))["permissions"]["deny"]


def _ask_rules() -> list[str]:
    return json.loads((_REPO_ROOT / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"]["ask"]


@pytest.mark.parametrize("command,own", [
    ("git push origin x", True), ("cd /tmp && git push", True), ("echo a\ncurl http://x", True),
    ("make something-not-listed-anywhere", True), ("rm agent-working/agent-monitoring/data/x", False),
])
def test_a_refusal_is_ours_unless_the_project_would_ask_the_owner(command, own):
    denial = hs.Denial("Bash", command, "r", "asyncAgent")
    assert hs.is_own_limit(denial, _settings_deny(), _ask_rules()) is own


def test_a_hook_refusal_is_not_ours():
    assert not hs.is_own_limit(hs.Denial("Bash", "ls", "r", "hook"), _settings_deny(), _ask_rules())


def test_the_settings_file_keeps_the_four_edit_guards_and_allows_only_the_queue_scripts_and_ruff_check():
    settings = json.loads((_REPO_ROOT / hw.HEADLESS_DIR / f"{ROLE}.json").read_text(encoding="utf-8"))["permissions"]
    assert {"Edit(**/CLAUDE.md)", "Write(**/CLAUDE.md)", "Bash(gh *)", "Bash(git push *)",
            "Bash(git -C *)", "Bash(git -c *)", "Bash(python3 *headless_cli stop*)"} <= set(settings["deny"])
    assert [a.split("/")[-1] for a in settings["allow"]] == ["rpg_light.sh *)", "host_ask.sh *)", "host_wait.sh *)", "ruff check *)",
                                                              "python -m codebase.health check)",
                                                              "python -m codebase.structure.import_contracts ci)"]


@pytest.mark.parametrize("tag,roles,scripts", [
    ("u24desktop", (ROLE, "rpg-implementer", "testing-implementer", "architecture-implementer-u24", "platform-implementer-u24"),
     {"ruff", "python", "rpg_light.sh", "host_ask.sh", "host_wait.sh"}),
    ("ubuntu", ("rpg-implementer-ubuntu", "codebase-implementer", "asset-implementer", "perf-implementer",
                "architecture-implementer", "platform-implementer", "agent-working-implementer", "viewer-implementer"), {"ruff", "python", "worker_tests.sh", "worker_mypy.sh", "worker_godot.sh"}),
])
def test_every_command_a_hosts_check_rules_name_is_one_its_workers_may_use(monkeypatch, tag, roles, scripts):
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: tag)
    rules = hw.load_limits(_REPO_ROOT, "HEAD").check_rules
    commands = [c for c in re.findall(r"`(/[^`]+)`", rules)]
    assert {c.split()[0].rsplit("/", 1)[-1] for c in commands} == scripts
    assert {c.split(" -m ", 1)[1] for c in commands if " -m " in c} == {"codebase.health check", "codebase.structure.import_contracts ci"}
    for role in roles:
        settings = json.loads((_REPO_ROOT / hw.HEADLESS_DIR / f"{role}.json").read_text(encoding="utf-8"))
        allowed = [r[len("Bash("):-1] for r in settings["permissions"]["allow"] if r.startswith("Bash(")]
        refused = [c for c in commands if not any(fnmatch.fnmatch(c, rule) for rule in allowed)]
        others = [c for name, c in re.findall(r"only for ([a-z0-9-]+): `(/[^`]+)`", rules) if name != role]
        assert refused == others, role  # a command of one role is refused to every other


def test_every_repository_script_in_the_check_rules_is_executable() -> None:
    """A worker calls it by its full path, so without the mode bit it gets "Permission denied" (rc 126)."""
    limits = (_REPO_ROOT / hw.HEADLESS_DIR / "limits.yaml").read_text(encoding="utf-8")
    scripts = {_REPO_ROOT / rest for rest in re.findall(r"/rpg-based-simulation/(tools/[^\s`]+)", limits)}
    assert _REPO_ROOT / "tools/sessions/worker_tests.sh" in scripts
    assert [str(s) for s in scripts if not os.access(s, os.X_OK)] == []


def test_every_report_flag_the_worker_rules_name_is_one_report_takes():
    for flag in set(re.findall(r"`(--[a-z-]+)`", hw.WORKER_RULES)) - {"--summary"}:
        value = "ok" if flag == "--status" else "x"
        hc._parser().parse_args(["report", "--status", "ok", flag, value])


@pytest.mark.parametrize("command,refused", [
    ("pytest tests/tools", True), ("pytest --version", True), ("python3 -m pytest --version", True),
    ("python -m pytest -q", True), (".venv/bin/python3 -m pytest -q", True), ("cd /tmp && pytest -q", True),
    ("python3 -m tools.sessions.headless_cli end TCK-NONE", True), ("python3 tools/sessions/headless_cli.py end T", True),
    ("python3 tools/sessions/headless_cli.py start --help", True), ("python3 tools/sessions/headless_cli.py stop r", True),
    ("/mnt/data2/rpg-measure/lib/rpg_light.sh /w tests/tools/test_x.py", False),
    ('python3 -m tools.sessions.headless_cli report --status ok --command "pytest: 3 passed" '
     '--evidence "the end of the run"', False),
])
def test_direct_pytest_and_end_are_refused_and_the_light_script_and_report_are_not(command, refused):
    assert any(hs.rule_matches(r, "Bash", command) for r in _settings_deny()) is refused


def test_an_inherited_api_key_never_reaches_the_worker(tmp_path):
    env = hw.worker_env({"ANTHROPIC_API_KEY": "k", "ANTHROPIC_AUTH_TOKEN": "t", "HOME": "/h"}, "seat", "r1", tmp_path)
    assert env["HOME"] == "/h" and not {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"} & set(env)


# ---- reconcile ------------------------------------------------------------------------------------

@pytest.mark.parametrize("events,report,expected", [((INIT, RESULT), {"status": "ok"}, "ok"), ((INIT,), {}, "died")])
def test_reconcile_closes_a_run_nobody_supervises_from_its_files(tmp_path, events, report, expected):
    record = _claim(tmp_path, supervisor=_dead())
    _stream(tmp_path, record, *events)
    _report(tmp_path, record, **report)
    hr.reconcile(tmp_path)
    done = hr.find_run(tmp_path, _rid())
    assert (done.status, done.rc) == (expected, None) and done.ended_at


def test_reconcile_leaves_a_claimed_run_whose_supervisor_lives(tmp_path):
    _claim(tmp_path)
    hr.reconcile(tmp_path)
    assert hr.find_run(tmp_path, _rid()).ended_at is None


def test_an_orphaned_worker_keeps_the_run_open_and_quiet_is_stalled_and_back(tmp_path, marked):
    record = _claim(tmp_path, supervisor=_dead())
    stream = _stream(tmp_path, record, INIT)
    marked(_rid())
    hr.reconcile(tmp_path)
    assert hr.is_orphaned(hr.find_run(tmp_path, _rid()))
    old = time.time() - hr.QUIET_AFTER_S - 60
    os.utime(stream, (old, old))
    hr.reconcile(tmp_path)
    assert (hr.find_run(tmp_path, _rid()).status, hr.find_run(tmp_path, _rid()).ended_at) == ("stalled", None)
    os.utime(stream)
    hr.reconcile(tmp_path)
    assert hr.find_run(tmp_path, _rid()).status == "running"


def test_stop_signals_only_processes_that_carry_the_run_marker(tmp_path, marked):
    record = _claim(tmp_path, supervisor=_dead())
    _stream(tmp_path, record, INIT)
    mine, other = marked(_rid()), marked(f"another-run-{_TAG}")
    done = hr.request_stop(tmp_path, _rid(), grace_s=2)
    assert done.status == "stopped" and mine.wait(timeout=5) is not None and other.poll() is None


def test_a_write_changes_only_its_own_fields(tmp_path):
    _claim(tmp_path)
    hr.update(tmp_path, _rid(), stop_requested=True)
    hr.update(tmp_path, _rid(), child={"pid": 1, "start": "1", "cmdline": "c"})
    assert hr.find_run(tmp_path, _rid()).stop_requested


# ---- status lines and seat view -------------------------------------------------------------------

def _closed_with_denial(tmp_path: Path, command: str) -> hr.RunRecord:
    for role in (PLANNER, "lead-planner-u24"):
        _seat(tmp_path, role)
    record = _claim(tmp_path, supervisor=_dead())
    folder = hr.run_dir(tmp_path, record.ticket_id, record.run_id)
    (folder / "settings.json").write_text((_REPO_ROOT / hw.HEADLESS_DIR / f"{ROLE}.json").read_text(), encoding="utf-8")
    (folder / "project_settings.json").write_text((_REPO_ROOT / ".claude/settings.json").read_text(), encoding="utf-8")
    _stream(tmp_path, record, INIT,
            {**RESULT, "permission_denials": [{"tool_name": "Bash", "tool_use_id": "t",
                                               "tool_input": {"command": command}}]})
    _report(tmp_path, record, status="ok")
    hr.reconcile(tmp_path)
    done = hr.find_run(tmp_path, _rid())
    assert done is not None
    return done


def test_a_hit_on_our_own_limit_keeps_the_workers_status_and_tells_only_the_planner(tmp_path):
    done = _closed_with_denial(tmp_path, "git push origin x")
    assert done.status == "ok" and done.denials[0]["ours"] and done.denials[0]["owner_sentence"] is None
    lines = sl.read(PLANNER, peek=True, root=tmp_path).lines
    assert len(lines) == 1 and "1 calls refused" in lines[0].summary
    assert not sl.read("lead-planner-u24", peek=True, root=tmp_path).lines


def test_a_run_that_went_on_after_a_refusal_is_marked_and_wait_shows_the_command(tmp_path, monkeypatch, capsys):
    done = _closed_with_denial(tmp_path, "grep -n x /elsewhere/console.log")
    assert hr.went_on_after_refusal(done) and hc._describe(done).endswith("  1 refused, went on")
    monkeypatch.setattr(hc.st, "state_root", lambda *_: tmp_path)
    assert hc.wait(argparse.Namespace(run_id=done.run_id, through_quiet=False, poll=0)) == hc.EXIT_OK
    assert "  refused Bash: grep -n x /elsewhere/console.log" in capsys.readouterr().out


@pytest.mark.parametrize("changed", [
    {"reported_status": "blocked"}, {"reported_status": None}, {"denials": []}, {"ended_at": None}])
def test_a_run_that_stopped_or_had_no_refusal_or_is_open_does_not_count_as_went_on(tmp_path, changed):
    done = _closed_with_denial(tmp_path, "grep -n x y")
    other = dataclasses.replace(done, **changed)
    assert not hr.went_on_after_refusal(other) and "went on" not in hc._describe(other)


def test_another_refusal_blocks_the_run_and_the_lead_gets_the_owners_sentence(tmp_path):
    command = "rm agent-working/agent-monitoring/data/x\n" + "y" * 400
    done = _closed_with_denial(tmp_path, command)
    assert done.status == "blocked" and "\n" not in done.denials[0]["command"]
    (line,) = sl.read("lead-planner-u24", peek=True, root=tmp_path).lines
    assert "I approve rm agent-working/agent-monitoring" in line.summary and len(line.summary) <= sl.SUMMARY_MAX


def test_a_crash_before_the_status_line_is_made_good_by_the_next_reconcile(tmp_path):
    _seat(tmp_path, PLANNER)
    record = _claim(tmp_path, supervisor=_dead())
    _stream(tmp_path, record, INIT, RESULT)
    hr.close(tmp_path, _rid(), 0)  # closed, never notified
    hr.reconcile(tmp_path)
    hr.reconcile(tmp_path)
    assert len(sl.read(PLANNER, peek=True, root=tmp_path).lines) == 1 and hr.find_run(tmp_path, _rid()).notified_at


def test_a_refused_action_line_that_cannot_be_posted_is_retried_without_repeating_the_planners(tmp_path, monkeypatch):
    post = sl.post

    def no_lead(sender, to, *a, **k):
        if to == "lead-planner-u24":
            raise sl.StatusError("no instance record")
        return post(sender, to, *a, **k)

    monkeypatch.setattr(sl, "post", no_lead)
    done = _closed_with_denial(tmp_path, "rm agent-working/agent-monitoring/data/x")
    assert hr.find_run(tmp_path, done.run_id).notified_at is None
    monkeypatch.setattr(sl, "post", post)
    _seat(tmp_path, "lead-planner-u24")
    hr.reconcile(tmp_path)
    assert hr.find_run(tmp_path, done.run_id).notified_at
    assert len(sl.read(PLANNER, peek=True, root=tmp_path).lines) == 1
    assert len(sl.read("lead-planner-u24", peek=True, root=tmp_path).lines) == 1


def test_the_shared_search_server_is_started_without_the_workers_identity(tmp_path, monkeypatch):
    seen = {}

    def popen(argv, **kw):
        seen.update(kw["env"])
        return type("P", (), {"pid": 1})()

    worker = hw.worker_env({"PATH": "/usr/bin"}, f"{ROLE}-3", "r1", tmp_path)
    for key, value in worker.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(search_shared, "_server_argv", lambda db: ["server"])
    monkeypatch.setattr(search_shared, "_server_cwd", lambda db: tmp_path)
    monkeypatch.setattr(search_shared.subprocess, "Popen", popen)
    search_shared._spawn(tmp_path, tmp_path / "knowledge.db")
    assert seen["PATH"] and not set(seen) & {hr.MARKER, "SEAT", "SESSION_ROLE", "GH_CONFIG_DIR", "GIT_SSH_COMMAND"}


def test_the_worker_env_carries_the_light_test_settings_of_limits_yaml(tmp_path):
    env = hw.worker_env({}, f"{ROLE}-3", "r1", tmp_path, hw.load_limits(_REPO_ROOT, "HEAD").worker_env)
    assert env["PY"].endswith("/python") and "rpg-measure" in env["RPG_LIGHT_CACHE_DIR"]


def test_claim_refuses_a_second_open_run_of_one_planner(tmp_path):
    hr.claim(tmp_path, _request(1), _me(), 3, 3, 1)
    with pytest.raises(hr.RunRefused, match=f"{PLANNER} already has the open run {_rid(1)}"):
        hr.claim(tmp_path, _request(2), _me(), 3, 3, 1)
    assert hr.claim(tmp_path, _request(2, planner="rpg-planner"), _me(), 3, 3, 1).ended_at is None


@pytest.mark.parametrize("tag,planner,limit", [
    ("u24desktop", "rpg-planner", 2), ("u24desktop", "testing-planner", 1), ("u24desktop", PLANNER, 1),
    ("ubuntu", "rpg-planner-ubuntu", 1), ("ubuntu", "rpg-planner", 1),
])
def test_only_rpg_planner_on_u24_may_have_two_open_runs(
        monkeypatch: pytest.MonkeyPatch, tag: str, planner: str, limit: int) -> None:
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: tag)
    assert hw.load_limits(_REPO_ROOT, "HEAD").open_runs_of(planner) == limit


def test_the_u24_rules_say_that_a_busy_light_script_is_tried_again(monkeypatch: pytest.MonkeyPatch) -> None:
    """The light script refuses while another check runs, so a second worker must not take that as a refused command."""
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: "u24desktop")
    rules = " ".join(hw.load_limits(_REPO_ROOT, "HEAD").check_rules.split())
    assert "`rpg-light.lock is held`, `an rpg-light scope is already running` or `MemAvailable`" in rules
    assert "busy, not a refused command: call `sleep 60`, then run the same command again" in rules


@pytest.mark.parametrize("tag,lead", [("u24desktop", "lead-planner-u24"), ("ubuntu", "lead-planner")])
def test_the_host_lead_follows_the_host_not_the_role_name(tmp_path, monkeypatch, tag, lead):
    monkeypatch.setattr(hr, "host_tag", lambda *a, **k: tag)
    assert _claim(tmp_path, role="rpg-implementer").host_lead == lead


def test_an_unlisted_host_is_refused_with_its_tag(monkeypatch):
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: "elsewhere")
    with pytest.raises(hr.RunRefused, match="host 'elsewhere' has no entry"):
        hw.load_limits(_REPO_ROOT, "HEAD")


def test_seat_status_shows_open_runs_only(tmp_path):
    _claim(tmp_path, 1)
    _claim(tmp_path, 2, supervisor=_dead())
    hr.reconcile(tmp_path)
    rows = {r["seat"]: r["tickets"] for r in seat_status._seats(tmp_path)}
    assert rows == {f"{ROLE}-3": ["TCK-1"]}


# ---- start pack -----------------------------------------------------------------------------------

def _tree(tmp_path: Path, plan: str | None = "the plan", tests: str | None = None) -> Path:
    wt = tmp_path / "tree"
    ticket = wt / TICKETS / "inprogress" / "TCK-1.md"
    ticket.parent.mkdir(parents=True)
    ticket.write_text("the ticket", encoding="utf-8")
    for name, text in (("plan.md", plan), ("test_plan.md", tests)):
        if text is not None:
            path = wt / STAGING_ARTIFACTS / "TCK-1" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return wt


def test_the_pack_holds_ticket_plan_and_step_and_cuts_later_items_by_name(tmp_path):
    pack = hw.build_pack(tmp_path / "s", _tree(tmp_path, tests="t" * 9000), "TCK-1", "build", "step one", cap_tokens=600)
    assert "the ticket" in pack and "the plan" in pack and "step one" in pack
    assert "Cut at the start-pack cap" in pack and "Test plan" in pack and len(pack) < 600 * hw.CHARS_PER_TOKEN + 200


def test_a_build_without_a_plan_and_an_oversized_plan_are_refused(tmp_path):
    with pytest.raises(hr.RunRefused, match="needs a plan.md"):
        hw.build_pack(tmp_path / "s", _tree(tmp_path, plan=None), "TCK-1", "build", "x", cap_tokens=20000)
    with pytest.raises(hr.RunRefused, match="start-pack cap"):
        hw.build_pack(tmp_path / "s", _tree(tmp_path / "b", plan="p" * 9000), "TCK-1", "build", "x", cap_tokens=500)


@pytest.mark.parametrize("folders,expected", [
    ((STORED_ARTIFACTS,), "stored_artifacts"), ((STAGING_ARTIFACTS,), "staging_artifacts"),
    ((STAGING_ARTIFACTS, STORED_ARTIFACTS), "stored_artifacts"),
])
def test_the_pack_takes_plan_and_test_plan_from_either_folder_and_the_stored_one_first(tmp_path, folders, expected):
    wt = _tree(tmp_path, plan=None)
    for folder in folders:
        for name in ("plan.md", "test_plan.md"):
            path = wt / folder / "TCK-1" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"{name} from {folder.name}", encoding="utf-8")
    pack = hw.build_pack(tmp_path / "s", wt, "TCK-1", "build", "x", cap_tokens=20000)
    assert f"plan.md from {expected}" in pack and f"test_plan.md from {expected}" in pack
    assert pack.count("plan.md from") == 2


def test_the_pack_says_when_a_refused_command_stops_a_worker_and_carries_the_host_checks(tmp_path):
    pack = hw.build_pack(tmp_path / "s", _tree(tmp_path), "TCK-1", "build", "x", cap_tokens=20000,
                         check_rules="- run `<worktree>/check.sh`\n")
    flat = " ".join(pack.split())
    assert "Change files only with Edit and Write" in flat
    assert "One plain command per call, searches too" in flat
    assert ("A refused command stays refused: do not repeat it in another form and do not get the same thing with "
            "another tool. If it only reads or checks, go on without it") in flat
    assert "If it could change, delete, push or send something, or you are not sure, stop at once" in flat
    assert "ends your run" not in flat
    assert "do not write the launcher's file name (`launch.py`) there: the report call can be refused." in flat
    assert "may be repeated" not in flat and "<check_rules>" not in pack
    assert f"- run `{tmp_path / 'tree'}/check.sh`" in pack


@pytest.mark.parametrize("folder", ["done", "done/some-batch"])
def test_a_fix_run_takes_a_closed_ticket_and_says_so_and_a_build_run_does_not(tmp_path, folder):
    wt = _tree(tmp_path)
    ticket = wt / TICKETS / folder / "TCK-1.md"
    ticket.parent.mkdir(parents=True)
    (wt / TICKETS / "inprogress" / "TCK-1.md").rename(ticket)
    pack = hw.build_pack(tmp_path / "s", wt, "TCK-1", "fix", "x", cap_tokens=20000)
    assert "the ticket" in pack and "do not run close_ticket.py" in " ".join(pack.split())
    with pytest.raises(hr.RunRefused, match="no in-progress ticket"):
        hw.build_pack(tmp_path / "s", wt, "TCK-1", "build", "x", cap_tokens=20000)


def _ended(state: Path, n: int, report: dict | None = None) -> hr.RunRecord:
    """An ended run of TCK-1, later numbers started later, with `report` as its report.json if given."""
    record = _claim(state, n, supervisor=_dead(), ticket_id="TCK-1")
    if report is not None:
        _report(state, record, **report)
    hr.close(state, record.run_id, 0)
    return hr.update(state, record.run_id, started_at=f"2026-12-27T00:00:{n:02d}Z")


def _pack(tmp_path: Path, cap_tokens: int = 20000, **tree) -> str:
    return hw.build_pack(tmp_path / "s", _tree(tmp_path, **tree), "TCK-1", "build", "step one", cap_tokens=cap_tokens)


def _note(tag: str) -> dict:
    return {"status": "ok", **{key: [f"{key} {tag}"] for key in ("evidence", "decided", "tried", "left")}}


def test_the_next_pack_holds_the_reports_text_decisions_failed_tries_and_what_is_left(tmp_path):
    _ended(tmp_path / "s", 1, _note("first"))
    pack = _pack(tmp_path)
    assert "# Previous runs" in pack
    for key in ("evidence", "decided", "tried", "left"):
        assert f"- {key}:\n  - {key} first" in pack


def test_a_run_without_a_report_still_gives_the_next_pack_its_state_commit_and_files(tmp_path):
    done = _ended(tmp_path / "s", 1)
    hr.update(tmp_path / "s", done.run_id, head_sha="abc123", changed_files=["tools/x.py"])
    pack = _pack(tmp_path)
    assert f"- status: {done.status}" in pack and "- head_sha: abc123" in pack and "tools/x.py" in pack
    assert "ended without one" in pack and "- evidence:" not in pack


@pytest.mark.parametrize("count,head", [(20, "- changed_files: ["), (21, "- changed_files: 21, the first 20: [")])
def test_a_long_changed_files_list_is_cut_in_the_pack_and_kept_in_the_record(
        tmp_path: Path, count: int, head: str) -> None:
    """20 paths are shown whole, 21 as the total and the first 20."""
    done = _ended(tmp_path / "s", 1)
    files = [f"tools/f{n:02d}.py" for n in range(count)]
    hr.update(tmp_path / "s", done.run_id, changed_files=files)
    pack = _pack(tmp_path)
    assert f"{head}{str(files[:20])[1:]}\n" in pack and ("tools/f20.py" not in pack)
    assert hr.find_run(tmp_path / "s", done.run_id).changed_files == files


def test_a_rulings_file_that_cannot_be_read_is_refused_and_not_left_out(tmp_path: Path) -> None:
    """The pack builder refuses too, for a file that went away after `start`."""
    with pytest.raises(hr.RunRefused, match="gone.md"):
        hw.build_pack(tmp_path / "s", _tree(tmp_path), "TCK-1", "build", "x", cap_tokens=20000,
                      rulings=tmp_path / "gone.md")


def test_the_ubuntu_check_rules_say_to_let_the_test_run_end_before_the_type_check(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """The two share a lock there, and the type check refuses when it is held."""
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: "ubuntu")
    rules = hw.load_limits(_REPO_ROOT, "HEAD").check_rules
    assert "let your own test run end before you start it" in " ".join(rules.split())


def test_the_ubuntu_rules_say_that_a_busy_check_script_is_tried_again(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two workers share one lock there; the words are those the scripts print."""
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: "ubuntu")
    rules = " ".join(hw.load_limits(_REPO_ROOT, "HEAD").check_rules.split())
    assert "busy, not a refused command: call `sleep 60`, then run the same command again" in rules
    for script, words in (("worker_tests.sh", "another worker test run holds"), ("worker_mypy.sh", "another worker check holds")):
        assert f"`{words}`" in rules
        assert f'refuse "{words} ' in (_REPO_ROOT / "tools/sessions" / script).read_text(encoding="utf-8")


def _start_grants() -> list[tuple[str, str]]:
    """(planner, the role its workers have) of every start grant in the registry."""
    roles = yaml.safe_load((_REPO_ROOT / "registries/session_authority.yaml").read_text(encoding="utf-8"))["authority"]
    return [(seat, grant["scope"].split()[0]) for seat, entry in roles.items() for grant in entry.get("grants", [])
            if "start_headless_worker" in grant["action"]]


@pytest.mark.parametrize("planner,role", _start_grants())
def test_every_granted_planner_can_start_its_worker(planner: str, role: str) -> None:
    """The role takes work from that planner, has a slot besides the regular seat, and has its permission file."""
    found = load_roster().role(role)
    assert found is not None and planner in found.accepts_dispatch_from
    assert found.max_sessions >= 2  # slot 1 is never given to a worker
    assert (_REPO_ROOT / hw.HEADLESS_DIR / f"{role}.json").is_file()


@pytest.mark.parametrize("tag,limit", [("u24desktop", 3), ("ubuntu", 2)])
def test_the_host_limits_are_the_owners(monkeypatch: pytest.MonkeyPatch, tag: str, limit: int) -> None:
    """rpg-private#2 8282540644 for ubuntu."""
    monkeypatch.setattr(hw, "host_tag", lambda *a, **k: tag)
    assert hw.load_limits(_REPO_ROOT, "HEAD").max_open_runs_per_host == limit


def test_a_third_run_gets_the_decisions_and_failed_tries_of_the_first_but_not_its_text(tmp_path):
    first = _ended(tmp_path / "s", 1, _note("first"))
    _ended(tmp_path / "s", 2, _note("second"))
    pack = _pack(tmp_path)
    assert f"## Earlier run {first.run_id}: build, {first.status}" in pack
    assert "decided first" in pack and "tried first" in pack
    assert "evidence first" not in pack and "left first" not in pack
    assert pack.index("evidence second") < pack.index("decided first")


def test_an_old_report_without_the_new_fields_is_read(tmp_path):
    _ended(tmp_path / "s", 1, {"status": "ok"})
    _ended(tmp_path / "s", 2, {"status": "ok", "evidence": ["old text"]})
    pack = _pack(tmp_path)
    assert "- evidence:\n  - old text" in pack and "- decided:" not in pack and "ended without one" not in pack


def test_at_a_small_cap_ticket_plan_and_step_stay_whole_and_the_previous_runs_are_named_as_cut(tmp_path):
    _ended(tmp_path / "s", 1, {"status": "ok", "evidence": ["e" * 9000]})
    pack = _pack(tmp_path, cap_tokens=600)
    assert "the ticket" in pack and "the plan" in pack and "step one" in pack
    assert "(Cut at the start-pack cap, read the files if needed: Previous runs.)" in pack


@pytest.mark.parametrize("flags,expected", [
    ([], ([], [], [])),
    (["--decided", "a", "--decided", "b", "--tried", "c", "--left", "d"], (["a", "b"], ["c"], ["d"])),
])
def test_report_writes_the_note_for_the_next_worker_and_needs_none_of_it(tmp_path, monkeypatch, flags, expected):
    record = _claim(tmp_path)
    monkeypatch.setattr(hc.st, "state_root", lambda *_: tmp_path)
    monkeypatch.setenv(hr.MARKER, record.run_id)
    assert hc.main(["report", "--status", "ok", *flags]) == 0
    written = json.loads((hr.run_dir(tmp_path, record.ticket_id, record.run_id) / "report.json").read_text())
    assert (written["decided"], written["tried"], written["left"]) == expected


@pytest.mark.parametrize("ended,peak,cost,tail", [
    (None, 250_000, 1.0, None),
    ("t", 0, 1.0, None),
    ("t", 129_400, 1.0, "  peak 129k context, 1.00 USD"),
    ("t", 199_999, None, "  peak 199k context"),
    ("t", 200_000, 2.5, "  peak 200k context, 2.50 USD  step too big for one run: cut the next one smaller"),
    ("t", 279_000, 4.0, "  peak 279k context, 4.00 USD  step too big for one run: cut the next one smaller"),
])
def test_the_line_of_an_ended_run_shows_its_peak_and_cost_and_a_hint_from_200k(tmp_path, ended, peak, cost, tail):
    record = _claim(tmp_path)
    record = hr.update(tmp_path, record.run_id, ended_at=ended, peak_context_tokens=peak, cost_usd=cost)
    line = hc._describe(record)
    if tail is None:
        assert line.endswith(ended or "open")
    else:
        assert line.endswith(f"  {ended}{tail}")


def test_the_worker_env_has_no_planner_identity_and_no_github_credentials(tmp_path):
    base = {"PATH": "/bin", "CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "p", "AI_AGENT": "a", "SEAT": "planner",
            "SESSION_ROLE": "planner", "GH_TOKEN": "t", "GITHUB_TOKEN": "t", "SSH_AUTH_SOCK": "/s",
            "HOST_QUEUE_ROOT": "/q", "ANTHROPIC_BASE_URL": "u"}
    env = hw.worker_env(base, "seat-3", "r1", tmp_path)
    assert env == {"PATH": "/bin", "HOST_QUEUE_ROOT": "/q", "ANTHROPIC_BASE_URL": "u", "SEAT": "seat-3",
                   "SESSION_ROLE": "seat-3", hr.MARKER: "r1", "GH_CONFIG_DIR": str(tmp_path / "gh"),
                   "GIT_SSH_COMMAND": "/bin/false", "GIT_TERMINAL_PROMPT": "0", "TMPDIR": "/tmp",
                   "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "gc.auto", "GIT_CONFIG_VALUE_0": "0"}
