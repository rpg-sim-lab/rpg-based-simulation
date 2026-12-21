"""Baseline choice and the once-on-change post of the SimQ nightly (fake gh and issue client; no network)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tools.rpg_measure import simq_nightly as sn
from tools.test_architecture.slow_regression_report import BOT_LOGIN

RUNS = [
    {"databaseId": 5, "event": "workflow_dispatch", "status": "completed", "conclusion": "success", "headSha": "d5"},
    {"databaseId": 4, "event": "schedule", "status": "completed", "conclusion": "failure", "headSha": "d4"},  # red night, artifact kept
    {"databaseId": 3, "event": "schedule", "status": "completed", "conclusion": "success", "headSha": "d3"},
]


def test_failed_scheduled_run_with_the_artifact_is_the_baseline_and_a_dispatch_is_skipped():
    assert sn.pick_baseline(RUNS, lambda run_id: True)["databaseId"] == 4


def test_a_run_without_the_artifact_is_skipped():
    assert sn.pick_baseline(RUNS, lambda run_id: run_id == 3)["databaseId"] == 3


def test_this_run_is_excluded_and_no_artifact_means_no_baseline():
    assert sn.pick_baseline(RUNS, lambda run_id: True, exclude_run_id="4")["databaseId"] == 3
    assert sn.pick_baseline(RUNS, lambda run_id: False) is None


def test_fetch_baseline_with_nothing_starts_a_new_baseline_and_never_raises(tmp_path):
    def gh(args):
        if args[0] == "run" and args[1] == "list":
            return json.dumps(RUNS)
        raise subprocess.CalledProcessError(1, "gh")

    out = tmp_path / "previous.json"
    assert sn.fetch_baseline(out, "9", gh).startswith("no baseline") and not out.exists()


def test_fetch_baseline_copies_the_rows_of_the_chosen_run(tmp_path):
    def gh(args):
        if args[1] == "list":
            return json.dumps(RUNS)
        target = Path(args[args.index("-D") + 1]); target.mkdir(parents=True); (target / "rows.json").write_text('{"sha": "x", "rows": [], "failures": []}')
        return ""

    out = tmp_path / "previous.json"
    assert "run 4" in sn.fetch_baseline(out, "9", gh) and json.loads(out.read_text())["sha"] == "x"


class FakeClient:
    def __init__(self):
        self.issues, self.comments, self.next = [], [], 1

    def list_issues(self):
        return [dict(i) for i in self.issues if i["state"] == "open"]

    def create_issue(self, title, body):
        self.issues.append({"number": self.next, "title": title, "body": body, "state": "open", "user_login": BOT_LOGIN, "labels": [sn.ISSUE_LABEL]}); self.next += 1

    def update_issue(self, number, title, body):
        self.issues[number - 1].update(title=title, body=body)

    def close_issue(self, number):
        self.issues[number - 1]["state"] = "closed"

    def comment(self, number, text):
        self.comments.append(text)


def result(*ids, sha="s"):
    cells = [{"key": i.split("/")[0], "pillar": i.split("/")[1], "kind": i.split("/")[2], "detail": "d", "id": i} for i in ids]
    return {"sha": sha, "previous_sha": None, "baseline": True, "new": cells, "known": [], "improved": [], "status_flips": [], "pins_only": [], "no_baseline_row": [],
            "failures": [], "cells": 1, "keys": 1, "red": False}


def test_a_new_move_posts_exactly_one_comment_and_the_same_move_next_night_posts_nothing():
    client = FakeClient()
    sn.post_issue(client, result(), "1", "o/r")  # nothing tracked, nothing to do
    sn.post_issue(client, result("k/AGENCY/band"), "2", "o/r")  # first run with a tracked set: creates the issue, no comment
    assert client.comments == []
    sn.post_issue(client, result("k/AGENCY/band", "k/COMBAT/score"), "3", "o/r")
    assert len(client.comments) == 1 and "NEW" in client.comments[0] and "COMBAT" in client.comments[0]
    known = result(); known["new"], known["known"] = [], result("k/AGENCY/band", "k/COMBAT/score")["new"]
    sn.post_issue(client, known, "4", "o/r")
    assert len(client.comments) == 1  # unchanged set: no repeat post


def test_a_fixed_move_posts_resolved():
    client = FakeClient()
    sn.post_issue(client, result("k/AGENCY/band"), "1", "o/r")
    sn.post_issue(client, result(), "2", "o/r")
    assert len(client.comments) == 1 and "RESOLVED" in client.comments[0]


def test_a_new_drift_inside_the_pins_posts_once_then_resolves():
    client = FakeClient()
    sn.post_issue(client, result("k/AGENCY/band"), "1", "o/r")
    sn.post_issue(client, result("k/AGENCY/band", "k/COMBAT/drift"), "2", "o/r")
    assert len(client.comments) == 1 and "NEW" in client.comments[0] and "COMBAT/drift" in client.comments[0]
    sn.post_issue(client, result("k/AGENCY/band"), "3", "o/r")  # next night the drift is neither new nor known
    assert len(client.comments) == 2 and "RESOLVED" in client.comments[1]


def test_a_status_flip_or_run_failure_night_posts_once_then_resolves():
    client = FakeClient()
    base = result("k/AGENCY/band")
    sn.post_issue(client, base, "1", "o/r")
    flip = result("k/AGENCY/band")
    flip["status_flips"] = [{"key": "k", "pillar": "COMBAT", "kind": "status", "detail": "B(0.6) -> no-data", "id": "k/COMBAT/status"}]
    flip["failures"] = [{"key": "j", "reason": "shard 1 failure"}]
    sn.post_issue(client, flip, "2", "o/r")
    assert len(client.comments) == 1 and "k/COMBAT/status" in client.comments[0] and "j/(all)/failure" in client.comments[0]
    sn.post_issue(client, flip, "3", "o/r")  # still flipped and failing: the same set, no repeat post
    assert len(client.comments) == 1
    sn.post_issue(client, base, "4", "o/r")
    assert len(client.comments) == 2 and "RESOLVED" in client.comments[1]
