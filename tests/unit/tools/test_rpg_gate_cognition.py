"""`rpg_gate_cognition`: the daily gate's goal-variety diff posts only a changed set of numbers and never fails."""

import json
from pathlib import Path

import pytest

from tools.test_architecture import rpg_gate_cognition as cog
from tools.test_architecture.slow_regression_report import BOT_LOGIN

WORLDS = ("w_a", "w_b")
BASE = {"w_a": {"goal_time_share": {"hunger": 0.2}, "directives": ["avenge"]}, "w_b": {"goal_time_share": {"hunger": 0.3}}}


class Client:
    def __init__(self):
        self.issues, self.comments = [], []

    def list_issues(self):
        return self.issues

    def create_issue(self, title, body):
        self.issues.append({"number": 3, "user_login": BOT_LOGIN, "labels": [cog.LABEL], "body": body})

    def list_comment_bodies(self, number):
        return self.comments

    def comment(self, number, text):
        self.comments.append(text)

    @property
    def posts(self):
        return [issue["body"] for issue in self.issues] + self.comments


def _tree(tmp_path: Path, current: dict, baseline: dict = BASE):
    tmp_path.mkdir(exist_ok=True)
    config = tmp_path / "config.yaml"
    config.write_text("worlds: [w_a, w_b]\nseeds: [43, 42]\nticks: 10\nstale_after_days: 30\n", encoding="utf-8")
    for world, metrics in current.items():
        (tmp_path / "now" / world).mkdir(parents=True)
        (tmp_path / "now" / world / cog.METRICS_FILE).write_text(json.dumps(metrics), encoding="utf-8")
    (tmp_path / "base").mkdir()
    for world, metrics in baseline.items():
        (tmp_path / "base" / f"{world}.json").write_text(json.dumps(metrics), encoding="utf-8")
    return ["diff", "--config", str(config), "--metrics", str(tmp_path / "now"), "--baseline", str(tmp_path / "base")]


def _changed(share: float) -> dict:
    return {**BASE, "w_a": {"goal_time_share": {"hunger": share}, "directives": ["avenge"]}}


def _run(tmp_path, current, client, baseline=BASE):
    args = _tree(tmp_path, current, baseline)
    return cog.main([*args, "--comment", "--repo", "o/r", "--run-id", "1", "--sha", "a" * 40], client_factory=lambda repo: client)


def test_the_baseline_numbers_are_not_posted_and_no_issue_is_created(tmp_path, capsys):
    client = Client()
    assert _run(tmp_path, BASE, client) == 0
    assert client.posts == [] and "same as the baseline" in capsys.readouterr().out


def test_the_first_change_creates_the_own_issue_and_is_posted_once(tmp_path):
    client = Client()
    assert _run(tmp_path / "one", _changed(0.5), client) == 0
    assert _run(tmp_path / "two", _changed(0.5), client) == 0
    assert len(client.issues) == 1 and client.comments == []
    assert cog.TRACKER_MARKER in client.posts[0] and "`goal_time_share.hunger`: 0.2 -> 0.5" in client.posts[0]


def test_a_return_to_the_baseline_is_posted_after_a_posted_change(tmp_path):
    client = Client()
    _run(tmp_path / "one", _changed(0.5), client)
    _run(tmp_path / "two", BASE, client)
    _run(tmp_path / "three", BASE, client)
    assert len(client.posts) == 2 and "same as the baseline" in client.comments[0]


def test_a_world_without_data_is_posted_once_when_it_stops_and_once_when_it_comes_back(tmp_path):
    client = Client()
    partial = {"w_b": BASE["w_b"]}
    for name, current in (("one", partial), ("two", partial), ("three", BASE), ("four", BASE)):
        _run(tmp_path / name, current, client)
    assert len(client.posts) == 2
    assert "**w_a**: no data" in client.posts[0] and "**w_a**: same as the baseline" in client.posts[1]


def test_a_world_without_data_does_not_mute_a_change_in_the_other(tmp_path):
    client = Client()
    _run(tmp_path / "one", {"w_b": BASE["w_b"]}, client)
    _run(tmp_path / "two", {"w_b": {"goal_time_share": {"hunger": 0.9}}}, client)
    assert len(client.posts) == 2 and "`goal_time_share.hunger`: 0.3 -> 0.9" in client.posts[1]


def test_a_world_without_a_stored_baseline_posts_nothing(tmp_path):
    client = Client()
    assert _run(tmp_path, _changed(0.5), client, {"w_a": BASE["w_a"]}) == 0
    assert client.posts == []


def test_a_broken_input_or_a_github_error_is_a_warning_and_exit_zero(tmp_path, capsys):
    class Broken(Client):
        def list_issues(self):
            raise OSError("no token")

    assert _run(tmp_path, _changed(0.5), Broken()) == 0
    assert "::warning" in capsys.readouterr().err


def test_many_changes_are_cut_with_their_count():
    lines = cog.change_lines({str(i): 1 for i in range(40)}, {str(i): 0 for i in range(40)})
    assert len(lines) == cog.MAX_CHANGES_PER_WORLD + 1 and lines[-1].startswith("- and 10 more")


def _kept_run(root: Path, run_id: str, **manifest):
    folder = root / "data" / "runs" / run_id
    folder.mkdir(parents=True)
    body = {"status": "COMPLETED", "metrics": {"dropped_events": 0}, **manifest}
    (folder / "manifest.json").write_text(json.dumps(body), encoding="utf-8")


@pytest.mark.parametrize("runs,reason", [
    ([], "found 0"),
    ([("rpg-gate-w_a-s43-x", {})], "found 0"),  # only the lowest seed is measured
    ([("rpg-gate-w_a-s42-x", {}), ("rpg-gate-w_a-s42-y", {})], "found 2"),
    ([("rpg-gate-w_a-s42-x", {"metrics": {"dropped_events": 2}})], "dropped 2"),
    ([("rpg-gate-w_a-s42-x", {"status": "TIMEOUT"})], "TIMEOUT"),
])
def test_a_replay_that_cannot_be_trusted_is_no_data(tmp_path, runs, reason):
    for run_id, manifest in runs:
        _kept_run(tmp_path, run_id, **manifest)
    config = tmp_path / "config.yaml"
    config.write_text("worlds: [w_a]\nseeds: [43, 42]\nticks: 10\nstale_after_days: 30\n", encoding="utf-8")
    problem = cog.measure_world(config, "w_a", tmp_path / "out", root=tmp_path)
    assert reason in problem
    assert json.loads((tmp_path / "out" / "w_a" / cog.NO_DATA_FILE).read_text())["reason"] == problem


def test_the_lowest_seed_replay_is_measured_by_the_real_metrics_tool(tmp_path):
    _kept_run(tmp_path, "rpg-gate-w_a-s42-x")
    update = {"entity_updates": {"1": {"strategic": {"projects_add_or_update": [{"id": "p", "kind": "hunger"}],
                                                    "current_project_id_set": "p"}}}}
    records = [{"tick": t, "event_type": "REFINED_UPDATE", "payload": {"update": update}} for t in (1, 5)]
    (tmp_path / "data" / "runs" / "rpg-gate-w_a-s42-x" / "chunk_0000.json").write_text(json.dumps(records), encoding="utf-8")
    config = tmp_path / "config.yaml"
    config.write_text("worlds: [w_a]\nseeds: [43, 42]\nticks: 10\nstale_after_days: 30\n", encoding="utf-8")
    assert cog.measure_world(config, "w_a", tmp_path / "out", root=tmp_path) is None
    metrics = cog.read_metrics(tmp_path / "out", ["w_a"])["w_a"]
    assert "hunger" in metrics["goal_time_share"]
