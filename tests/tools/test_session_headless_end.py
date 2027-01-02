"""`headless_cli end` on a scratch repository with a fake `gh`: one test per refusal, the rows carried out, the
removal, and the planner's SessionStart line (TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402
from tools.sessions import headless_cli as hc  # noqa: E402
from tools.sessions import headless_end as he  # noqa: E402
from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import headless_worker as hw  # noqa: E402
from tools.sessions import session_start_hook as hook  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions.roster import AUTHORITY_REL_PATH, load_roster  # noqa: E402

ROLE = "agent-working-implementer-u24"
PLANNER = "agent-working-planner-u24"
ROLES_FILE = Path("registries/session_roles.yaml")
SHARD = AGENT_MONITORING / "data" / "2026-W52" / "topic.tools.jsonl"
NEW_SHARD = SHARD.with_name("topic.events.jsonl")
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
FAKE_GH = '#!/bin/sh\nprintf "%s" "$GH_JSON"\nexit "${GH_RC:-0}"\n'
GRANT = f"""authority:
  {PLANNER}:
    grants:
      - action: [start_headless_worker, end_headless_worktree]
        scope: s
        date: 2026-12-23
        quote: q
        source: "rpg-private#2 1234567890"
"""


def _git(tree: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(tree), *args], check=True, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


def _write(tree: Path, rel: Path | str, text: str) -> None:
    (tree / rel).parent.mkdir(parents=True, exist_ok=True)
    (tree / rel).write_text(text, encoding="utf-8")


def _commit(tree: Path, message: str) -> None:
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", message)


class World:
    def __init__(self, tmp: Path, monkeypatch, grant: str):
        origin, self.main = tmp / "origin.git", (tmp / "main").resolve()
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.main)], check=True)
        _write(self.main, ".gitignore", "__pycache__/\n*.log\ntmp/*\nreports/*\ndata/runs/\n.claude/worktrees/\nvisual_assets/catalog/.store.lock*\n")
        for rel in ("viewer/.gitignore", "viewer/addons/gdUnit4/plugin.gd"):
            _write(self.main, rel, (_REPO_ROOT / rel).read_text(encoding="utf-8"))
        (self.main / "registries").mkdir()
        shutil.copy(_REPO_ROOT / ROLES_FILE, self.main / ROLES_FILE)
        _write(self.main, AUTHORITY_REL_PATH, grant)
        _write(self.main, SHARD, '{"row": 1}\n')
        _write(self.main, hw.LIMITS_FILE, (_REPO_ROOT / hw.LIMITS_FILE).read_text(encoding="utf-8"))
        _commit(self.main, "init")
        _git(self.main, "remote", "add", "origin", str(origin))
        _git(self.main, "push", "-q", "origin", "main")
        self.wt = self.tree("ticket-tree", "topic")
        self.caller = self.tree("planner-tree", "planner-topic")
        self.state = st.state_root(self.main)
        self.head = _git(self.wt, "rev-parse", "HEAD")
        self.environ = {"SESSION_ROLE": PLANNER}
        fake = tmp / "bin" / "gh"
        _write(tmp, "bin/gh", FAKE_GH)
        fake.chmod(0o755)
        monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
        self.monkeypatch = monkeypatch
        self.pr("MERGED", self.head)

    def tree(self, name: str, branch: str) -> Path:
        path = self.main / ".claude" / "worktrees" / name
        _git(self.main, "worktree", "add", "-q", "-b", branch, str(path))
        return path

    def pr(self, state: str, head: str) -> None:
        self.monkeypatch.setenv("GH_JSON", json.dumps([{"number": 7, "state": state, "headRefOid": head}]))

    def run(self, ended: bool = True, worktree: Path | None = None) -> hr.RunRecord:
        request = hr.RunRequest(run_id="r1", ticket_id="TCK-1", role=ROLE, phase="build", step="s", planner=PLANNER,
                                session_id="s", worktree=str(worktree or self.wt), branch="topic",
                                base_sha=self.head, timeout_s=60, max_budget_usd=1.0)
        hr.claim(self.state, request, st.process_identity(os.getpid()), 3, 3, 9)
        return hr.update(self.state, "r1", ended_at="2026-12-23T01:00:00Z", status="ok") if ended \
            else hr.find_run(self.state, "r1")

    def end(self) -> he.Ended:
        return he.end(self.main, self.state, "TCK-1", self.caller, self.environ)

    def refused(self, check: str) -> str:
        before = (_git(self.main, "worktree", "list"), self.files())
        with pytest.raises(hr.RunRefused, match=f"^{check}: ") as caught:
            self.end()
        assert (_git(self.main, "worktree", "list"), self.files()) == before
        return str(caught.value)

    def files(self) -> dict:
        return {str(p): p.read_bytes() for tree in (self.wt, self.caller) for p in sorted(tree.rglob("*"))
                if p.is_file()}


@pytest.fixture(autouse=True)
def _listed_host(monkeypatch):
    for module in (hr, hw):  # CI's hostname has no entry in limits.yaml
        monkeypatch.setattr(module, "host_tag", lambda *a, **k: "u24desktop")


@pytest.fixture
def make(tmp_path, monkeypatch):
    return lambda grant=GRANT: World(tmp_path, monkeypatch, grant)


def test_all_checks_passing_removes_only_the_ticket_worktree_and_keeps_the_branch(make):
    world = make()
    world.run()
    _write(world.wt, "src/__pycache__/x.pyc", "c")
    _write(world.wt, "tmp/config_change.log", "{}")
    done = world.end()
    assert (done.pr, done.saved_rows, done.saved_to) == (7, 0, ())
    assert not world.wt.exists() and world.caller.is_dir()
    assert _git(world.main, "rev-parse", "topic") == world.head


def test_unsaved_rows_go_to_the_callers_shard_and_only_the_new_ones(make):
    world = make()
    world.run()
    with (world.wt / SHARD).open("a") as out:
        out.write('{"row": 2}\n')
    _write(world.wt, NEW_SHARD, '{"event": 1}\n')
    _write(world.caller, SHARD.with_name("planner-topic.tools.jsonl"), '{"mine": 1}')
    done = world.end()
    week = world.caller / SHARD.parent
    assert (week / "planner-topic.tools.jsonl").read_text() == '{"mine": 1}\n{"row": 2}\n'
    assert (week / "planner-topic.events.jsonl").read_text() == '{"event": 1}\n'
    assert (world.caller / SHARD).read_text() == '{"row": 1}\n'  # the same-named shard is not written
    assert done.saved_rows == 2 and len(done.saved_to) == 2 and not world.wt.exists()


def test_another_planners_worker_is_refused(make):
    """A planner with the grant removes only the worktrees of its own workers."""
    world = make(GRANT + GRANT.replace("authority:\n", "").replace(PLANNER, "rpg-planner"))
    world.run()
    world.environ = {"SESSION_ROLE": "rpg-planner"}
    assert f"is a worker of {PLANNER}, not of rpg-planner" in world.refused("planner")


def test_no_run_record_is_refused(make):
    make().refused("run-record")


def test_an_open_run_is_refused(make):
    world = make()
    world.run(ended=False)
    world.refused("run-closed")


@pytest.mark.parametrize("state,same,check", [("OPEN", True, "pr-merged"), ("CLOSED", True, "pr-merged"),
                                              ("MERGED", False, "pr-head")])
def test_a_pr_that_is_not_merged_at_the_branch_head_is_refused(make, state, same, check):
    world = make()
    world.run()
    world.pr(state, world.head if same else "0" * 40)
    world.refused(check)


@pytest.mark.parametrize("name,value", [("GH_RC", "1"), ("GH_JSON", "not json")])
def test_an_unreadable_gh_is_refused(make, monkeypatch, name, value):
    world = make()
    world.run()
    monkeypatch.setenv(name, value)
    assert "could not be read" in world.refused("pr-merged")


@pytest.mark.parametrize("rel", ["notes.txt", ".gitignore"])
def test_a_status_entry_outside_the_shards_is_refused(make, rel):
    world = make()
    world.run()
    _write(world.wt, rel, "changed\n")
    world.refused("status")


def test_an_unknown_ignored_file_is_refused(make):
    world = make()
    world.run()
    _write(world.wt, "tmp/keep-me", "x")
    assert "tmp/keep-me" in world.refused("ignored")


RUN = "run_1798293360_5169_2365419_ae3b6b20"
RESTORED = "restored_f2_roundtrip_2419395_6da52da0"
HASHSEED = "replay_hashseed_plain_2419395"
SCORED = "crowded_frontier_42_600_2419395_6da52da0"
STATUS = "workers/live-worker-6da52da0.json"


def _with_run(make, run_id: str = RUN) -> World:
    world = make()
    world.run()
    _write(world.wt, f"data/runs/{run_id}" + ("" if run_id.endswith(".json") else "/manifest.json"), "{}")
    return world


def test_test_output_and_uncited_runs_go_with_the_worktree_and_are_named(make):
    world = _with_run(make)
    for rel in (f"data/runs/{RESTORED}/m.json", "reports/certification/release_report.md", "tmp/test_run/t.jsonl",
                "tmp/reports/phase1/scenario1_growth_scorecard.json"):
        _write(world.wt, rel, "xx")
    done = world.end()
    assert (done.output.files, done.output.size, done.output.runs) == (5, 10, (RESTORED, RUN))
    assert not world.wt.exists()


def test_what_an_ordinary_test_run_leaves_goes_even_when_a_text_names_a_fixed_folder(make):
    """The folders a real worker left: a fixed test run id, two made-up names and the asset store's lock."""
    world = _with_run(make, HASHSEED)
    _write(world.main, ".claude/handover/planner.md", "cleaned: fieldparity_0")
    for rel in ("data/runs/fieldparity_0/m.json", f"data/runs/{STATUS}", "data/runs/workers/worker-ae3b6b20.json",
                "visual_assets/catalog/.store.lock"):
        _write(world.wt, rel, "x")
    done = world.end()
    assert (done.output.files, done.output.runs) == (5, (HASHSEED, STATUS, "workers/worker-ae3b6b20.json"))


def test_what_the_wide_tests_leave_goes_too(make):
    """The leftovers that kept the folders of merged workers: fixed names of tests, a server log and a scored run."""
    world = _with_run(make, SCORED)
    rels = ["uvicorn.log", "reports/test_timeout/r.md", "reports/test_wipe/r.md"] + [f"data/runs/{name}/m.json" for name in (
        "run-observer-test", "simq-wire-test", "broker-config-test", "disabled-inprocess", "disabled-broker",
        "kernel-shutdown-ordering-hazard-test")]
    for rel in rels:
        _write(world.wt, rel, "x")
    done = world.end()
    assert (done.output.files, done.output.runs) == (len(rels) + 1, (SCORED,))


def test_what_the_engine_and_the_art_export_write_into_the_viewer_goes_too(make):
    world = make()
    world.run()
    for rel in ("viewer/.godot/imported/a.ctex", "viewer/art/export/names.json", "viewer/addons/gdUnit4/plugin.gd.uid",
                "viewer/addons/gdUnit4/src/ui/a.gd.uid", "viewer/addons/gdUnit4/src/ui/a.svg.import"):
        _write(world.wt, rel, "x")
    world.end()
    assert not world.wt.exists()


@pytest.mark.parametrize("rel,named", [
    ("viewer/reports/r.html", "viewer/reports/"), ("viewer/art/.export-a/new/p.png", "viewer/art/.export-a/"),
    ("data/runs/crowded_frontier_42_600/m.json", "data/runs/crowded_frontier_42_600 (not"),
    ("data/runs/disabled-study/m.json", "data/runs/disabled-study (not"), ("logs/uvicorn.log", "logs/uvicorn.log"),
    ("data/runs/workers/w-1.json", "data/runs/workers/w-1.json (not"),
    ("data/runs/workers/sub/worker-ae3b6b20.json", "data/runs/workers/sub/worker-ae3b6b20.json (not"),
    ("data/runs/fieldparity_300/m.json", "data/runs/fieldparity_300 (not"),
    ("data/runs/replay_hashseed_study/m.json", "data/runs/replay_hashseed_study (not"),
    ("visual_assets/catalog/.store.lock.old", "visual_assets/catalog/.store.lock.old"),
    ("reports/my_study/table.md", "reports/my_study/"), ("tmp/reports/notes.md", "tmp/reports/"),
    ("data/runs/loose.json", "data/runs/loose.json"),
    ("data/runs/nightly-batch-s42-f92df882/m.json", "data/runs/nightly-batch-s42-f92df882 (not"),
    ("data/runs/run_baseline/m.json", "data/runs/run_baseline (not")])
def test_output_nobody_listed_is_refused_beside_output_that_is(make, rel, named):
    world = _with_run(make)
    _write(world.wt, rel, "x")
    why = world.refused("ignored")
    assert named in why and RUN not in why


def test_a_link_in_a_listed_folder_is_removed_without_what_it_points_to(make, tmp_path):
    world = _with_run(make)
    _write(tmp_path, "elsewhere/result.md", "keep")
    (world.wt / "data/runs" / RUN / "link").symlink_to(tmp_path / "elsewhere")
    world.end()
    assert (tmp_path / "elsewhere/result.md").read_text() == "keep"


def test_a_run_older_than_the_workers_first_run_is_refused(make):
    world = _with_run(make)
    started = datetime.fromisoformat(hr.find_run(world.state, "r1").started_at).timestamp()
    os.utime(world.wt / "data/runs" / RUN / "manifest.json", (started - 1, started - 1))
    assert f"{RUN} (older" in world.refused("ignored")


@pytest.mark.parametrize("run_id,text", [(RUN, "see run_1798293360"), (RESTORED, RESTORED), (HASHSEED, HASHSEED),
                                         (SCORED, "crowded_frontier_42_600_2419395"),
                                         (STATUS, "live-worker-6da52da0")])
@pytest.mark.parametrize("place", ["main", "open branch", "pr", "report", "handover"])
def test_a_cited_run_is_refused(make, monkeypatch, run_id, text, place):
    world = _with_run(make, run_id)
    ticket = "agent-working/tickets/done/TCK-9.md"
    if place == "main":
        _write(world.main, ticket, text)
        _commit(world.main, "cite")
        _git(world.main, "push", "-q", "origin", "main")
        _git(world.main, "reset", "-q", "--hard", "HEAD~1")
    elif place == "open branch":
        _write(world.caller, ticket, text)
        _commit(world.caller, "cite")
    elif place == "pr":
        rows = json.loads(os.environ["GH_JSON"])
        monkeypatch.setenv("GH_JSON", json.dumps([{**rows[0], "body": text}]))
    elif place == "report":
        _write(hr.run_dir(world.state, "TCK-1", "r1"), "report.json", json.dumps({"evidence": [text]}))
    else:
        _write(world.main, ".claude/handover/planner.md", text)
    assert run_id in world.refused("ignored")


@pytest.mark.parametrize("broken", ["_checked_out", "_pr_text"])
def test_a_place_that_cannot_be_searched_refuses(make, monkeypatch, broken):
    world = _with_run(make)

    def fail(*_):
        raise he.ho.CitationsUnreadableError("unreadable")

    monkeypatch.setattr(he.ho, broken, fail)
    assert "cannot tell whether" in world.refused("ignored")


def test_the_main_checkout_a_shared_worktree_and_a_live_lease_are_refused(make):
    world = make()
    world.run(worktree=world.main)
    assert "main checkout" in world.refused("worktree")
    shared = world.tree(load_roster(world.main).role(ROLE).worktree, "shared-topic")
    hr.update(world.state, "r1", worktree=str(shared))
    assert "shared" in world.refused("worktree")
    hr.update(world.state, "r1", worktree=str(world.wt))
    st.take_lease(world.state, world.wt, ROLE, "s", st.process_identity(os.getpid()))
    world.refused("lease")


def test_a_grant_only_on_the_callers_branch_is_refused(make):
    world = make(grant="authority: {}\n")
    world.run()
    _write(world.caller, AUTHORITY_REL_PATH, GRANT)
    _commit(world.caller, "grant")
    world.refused("authority")


@pytest.mark.parametrize("environ", [{}, {"SESSION_ROLE": ROLE}, {"SESSION_ROLE": PLANNER, hr.MARKER: "r1"}])
def test_a_caller_without_the_grant_or_a_worker_is_refused(make, environ):
    world = make()
    world.run()
    world.environ = environ
    world.refused("authority")


def test_the_planner_alone_is_told_of_its_open_runs(make, monkeypatch):
    world = make()
    record = world.run(ended=False)
    monkeypatch.setattr(hr, "reconcile", lambda _root: None)
    roster = load_roster(_REPO_ROOT)
    (line,) = hook.open_run_lines(roster.role(PLANNER), PLANNER, world.state)
    assert "headless_cli wait r1" in line and record.ticket_id in line
    assert hook.open_run_lines(roster.role(ROLE), ROLE, world.state) == []
    hr.update(world.state, "r1", ended_at="2026-12-23T01:00:00Z")
    assert hook.open_run_lines(roster.role(PLANNER), PLANNER, world.state) == []


# ---- start --------------------------------------------------------------------------------------

def _start(world: World, monkeypatch, *extra: str, environ: str = PLANNER, planner: str = PLANNER) -> None:
    """`_granted_limits` as `start` runs it, in the scratch repository."""
    monkeypatch.setattr(hc, "_REPO_ROOT", world.main)
    monkeypatch.setenv("SESSION_ROLE", environ)
    monkeypatch.delenv(hr.MARKER, raising=False)
    args = hc._parser().parse_args(["start", "--ticket", "TCK-9", "--role", ROLE, "--phase", "build", "--step", "s",
                                    "--planner", planner, "--worktree", str(world.wt), *extra])
    return hc._granted_limits(args)


def test_a_granted_planner_starts_with_the_limits_of_origin_main(make, monkeypatch):
    world = make()
    assert _start(world, monkeypatch) == (90 * 60, 15.0)
    assert _start(world, monkeypatch, "--timeout", "10", "--budget", "1") == (600, 1.0)


def test_limits_raised_only_in_the_callers_tree_have_no_effect(make, monkeypatch):
    world = make()
    raised = (world.main / hw.LIMITS_FILE).read_text().replace("budget_usd: 15", "budget_usd: 500")
    (world.main / hw.LIMITS_FILE).write_text(raised)
    _commit(world.main, "raised here only")
    assert _start(world, monkeypatch)[1] == 15.0


@pytest.mark.parametrize("extra,who,match", [
    ((), {"environ": ROLE}, "^authority: "),
    ((), {"planner": "agent-working-designer-u24"}, "is not you"),
    (("--budget", "16"), {}, "--budget"),
    (("--timeout", "91"), {}, "--timeout"),
    (("--settings-ref", "HEAD"), {}, "--settings-ref"),
])
def test_each_start_refusal(make, monkeypatch, extra, who, match):
    world = make()
    with pytest.raises(hr.RunRefused, match=match):
        _start(world, monkeypatch, *extra, **who)
    assert hr.all_runs(world.state) == []


def test_a_start_grant_only_on_the_callers_branch_is_refused(make, monkeypatch):
    world = make(grant="authority: {}\n")
    _write(world.main, AUTHORITY_REL_PATH, GRANT)
    _commit(world.main, "grant here only")
    with pytest.raises(hr.RunRefused, match="^authority: "):
        _start(world, monkeypatch)


def test_a_fourth_open_run_is_refused(make):
    world = make()
    limit = hw.load_limits(world.main).max_open_runs_per_host
    for n in range(limit + 1):
        request = hr.RunRequest(run_id=f"r{n}", ticket_id=f"TCK-{n}", role=ROLE, phase="build", step="s",
                                planner=PLANNER, session_id="s", worktree=f"/w{n}", branch="b", base_sha="0",
                                timeout_s=60, max_budget_usd=1.0)
        if n < limit:
            hr.claim(world.state, request, st.process_identity(os.getpid()), 9, limit, 9)
        else:
            with pytest.raises(hr.RunRefused, match="limit is 3"):
                hr.claim(world.state, request, st.process_identity(os.getpid()), 9, limit, 9)
