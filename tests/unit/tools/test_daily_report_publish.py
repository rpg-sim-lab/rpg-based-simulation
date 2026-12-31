"""The daily world report is posted from the host (TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE). Nothing real is sent."""
from __future__ import annotations

import fcntl
import json
import subprocess

import pytest

from tools.test_architecture import daily_report_post as post
from tools.test_architecture import daily_report_publish as publish
from tools.test_architecture import daily_report_text as writer

SOURCE, TARGET = "example/source", "example/private-reports"
BATCH = "nightly-batch-summary"


def report(run_id, login=post.BOT, extra=""):
    return {"id": run_id, "login": login, "url": f"u{run_id}", "body": post.with_run_mark(f"{writer.MARKER}\n# Daily world review: 2026-01-01\n{extra}", run_id)}


def run(run_id, event="schedule", status="completed", conclusion="success", branch="main"):
    return {"id": run_id, "event": event, "status": status, "conclusion": conclusion, "created_at": "2026-01-02T18:00:00Z", "head_branch": branch}


def down():
    raise subprocess.CalledProcessError(1, "gh")


class Fake:
    def __init__(self, *runs, artifacts=None, visibility="PRIVATE"):
        self.all_runs, self.names = list(runs), artifacts or {}
        self.issues = {(SOURCE, 1355): [report(1)], (TARGET, 7): []}
        self.seen, self.who, self.creates, self.updates, self.given = visibility, post.OWNER, [], [], []
        self.broken, self.text_error, self.commit_here = set(), None, True

    def login(self):
        return self.who

    def source_repo(self):
        return SOURCE

    def visibility(self, repo):
        return down() if "visibility" in self.broken else self.seen

    def comments(self, repo, issue):
        return down() if repo in self.broken else list(self.issues[(repo, issue)])

    def runs(self, repo):
        return list(reversed(self.all_runs))

    def one_run(self, repo, run_id):
        return next(one for one in self.all_runs if one["id"] == run_id)

    def artifacts(self, repo, run_id):
        return self.names.get(run_id, {BATCH: False})

    def download(self, repo, run_id, which, name, out):
        if "download" in self.broken:
            down()
        out.mkdir(parents=True, exist_ok=True)
        if which == "-n":
            (out / "summary.json").write_text(json.dumps({"run_id": run_id, "sha": "a" * 40}), encoding="utf-8")

    def has_commit(self, sha):
        return self.commit_here

    def text(self, repo, summary, records, technical, comments):
        if self.text_error:
            raise self.text_error
        self.given.append([c["body"] for c in comments])
        return f"{writer.MARKER}\n# Daily world review: 2026-01-02\nbatch {summary['run_id']}, see #12\n"

    def create(self, repo, issue, body):
        self.creates.append((repo, issue))
        self.issues[(repo, issue)].append({"id": 100 + len(self.creates), "login": self.who, "body": body, "url": "u"})

    def update(self, repo, issue, comment_id, body):
        self.updates.append((repo, issue, comment_id))


@pytest.fixture
def state(tmp_path):
    (tmp_path / "target.json").write_text(json.dumps({"repo": TARGET, "issue": 7}), encoding="utf-8")
    return tmp_path


def bodies(client):
    return [c["body"] for c in client.issues[(TARGET, 7)]]


def test_each_finished_batch_is_posted_once_oldest_first(state):
    client = Fake(run(2), run(3))
    assert publish.main([], client, state) == 0 and publish.main([], client, state) == 0
    assert [f"<!-- run={n} -->" in body for n, body in zip((2, 3), bodies(client))] == [True, True]
    assert client.creates == [(TARGET, 7)] * 2 and not client.updates
    assert f"see {SOURCE}#12" in bodies(client)[0]
    assert any("<!-- run=2 -->" in body for body in client.given[1])  # the first report is among the earlier ones of the second


def test_a_run_still_going_holds_back_the_ones_after_it(state):
    client = Fake(run(2), run(3, status="in_progress"), run(4))
    publish.main([], client, state)
    assert len(bodies(client)) == 1 and "batch 2" in bodies(client)[0]


@pytest.mark.parametrize("conclusion, names, said", [("success", {}, "No run today"), ("failure", {}, "The run failed"),
                                                     ("success", {BATCH: True}, "could not be written")])
def test_a_scheduled_run_without_a_readable_batch_gets_a_text_that_says_so(state, conclusion, names, said):
    client = Fake(run(2, conclusion=conclusion), artifacts={2: names})
    publish.main([], client, state)
    assert said in bodies(client)[0] and f"github.com/{SOURCE}/actions/runs/2" in bodies(client)[0]


def test_a_report_that_cannot_be_built_is_said(state):
    client = Fake(run(2))
    client.text_error = KeyError("cells")
    assert publish.main([], client, state) == 0 and "could not be written" in bodies(client)[0]


def test_a_run_by_hand_that_was_no_batch_gets_nothing(state):
    client = Fake(run(2, event="workflow_dispatch"), run(3), artifacts={2: {"nightly-batch-other": False}})
    publish.main([], client, state)
    assert len(bodies(client)) == 1 and "batch 3" in bodies(client)[0]


def test_at_most_five_reports_in_one_call(state):
    client = Fake(*(run(n) for n in range(2, 10)))
    publish.main([], client, state)
    assert len(bodies(client)) == 5 and "batch 6" in bodies(client)[-1]


def test_a_second_job_at_the_same_time_posts_nothing(state, capsys):
    client = Fake(run(2))
    with open(state / "lock", "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert publish.main([], client, state) == 0
    assert not client.creates and "another job" in capsys.readouterr().out


@pytest.mark.parametrize("target", [None, "not json", "[]", json.dumps({"repo": TARGET}), json.dumps({"repo": SOURCE.upper(), "issue": 7})])
def test_without_a_usable_target_nothing_is_posted(tmp_path, target):
    if target is not None:
        (tmp_path / "target.json").write_text(target, encoding="utf-8")
    client = Fake(run(2))
    assert publish.main([], client, tmp_path) == 2 and not client.creates


@pytest.mark.parametrize("setting, value", [("seen", "PUBLIC"), ("seen", "INTERNAL"), ("broken", {"visibility"}), ("broken", {SOURCE}),
                                            ("broken", {TARGET}), ("broken", {"download"}), ("who", "someone"), ("commit_here", False)])
def test_when_something_is_wrong_or_unreadable_nothing_is_posted(state, setting, value, capsys):
    client = Fake(run(2))
    setattr(client, setting, value)
    assert publish.main([], client, state) == 2 and not client.creates
    assert len(capsys.readouterr().out.strip().splitlines()) == 1


def test_without_a_run_mark_in_either_issue_nothing_is_posted(state):
    client = Fake(run(2))
    client.issues[(SOURCE, 1355)] = []
    assert publish.main([], client, state) == 2 and not client.creates


def test_the_reports_of_both_issues_count_and_go_into_the_text(state):
    client = Fake(run(2), run(3), run(4))
    client.issues[(TARGET, 7)] = [report(2, post.OWNER, "on the new issue")]
    publish.main([], client, state)
    assert ["batch 3" in bodies(client)[1], "batch 4" in bodies(client)[2], len(bodies(client))] == [True, True, 3]
    assert "<!-- run=1 -->" in client.given[0][0] and "on the new issue" in client.given[0][1]


def test_a_chosen_run_with_a_report_changes_the_comment_on_the_target(state):
    client = Fake(run(2))
    client.issues[(TARGET, 7)] = [report(2, post.OWNER)]
    assert publish.main(["--run-id", "2"], client, state) == 0
    assert client.updates == [(TARGET, 7, 2)] and not client.creates


@pytest.mark.parametrize("chosen", [run(2, status="in_progress"), run(2, branch="other")])
def test_a_chosen_run_that_is_not_a_finished_run_of_main_is_refused(state, chosen):
    client = Fake(chosen)
    assert publish.main(["--run-id", "2"], client, state) == 2 and not client.creates


def test_a_dry_run_writes_the_text_and_needs_no_target(tmp_path):
    client = Fake(run(2))
    assert publish.main(["--dry-run", "--out", str(tmp_path / "out")], client, tmp_path / "no_state") == 0
    body = (tmp_path / "out" / "2.md").read_text(encoding="utf-8")
    assert "<!-- run=2 -->" in body and f"{SOURCE}#12" in body and not client.creates and not (tmp_path / "no_state").exists()
