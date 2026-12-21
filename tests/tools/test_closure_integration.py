"""TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS: L3 integration rows appended at week close."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (REPO_ROOT, REPO_ROOT / "tools", REPO_ROOT / "tools" / "agent-monitoring"):
    sys.path.insert(0, str(_p))

import closure_integration as ci  # noqa: E402
import closure_view  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from closure_support import OK_CHECKS, PR, commit_all, fake_gh, git, put, record  # noqa: E402


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "main")
    return tmp_path


def rows_of(data, week):
    p = data / week / ci.FILE_NAME
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def append(repo, data, week="2026-W51", gh=None):
    return ci.append_for_week(week, data, repo, ref="main", run_command=gh or fake_gh(PR, OK_CHECKS))


def test_week_close_appends_one_row_with_merge_and_ci_facts(repo, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    put(repo, record())
    commit_all(repo, "TCK-A: close (#12)")
    assert append(repo, data) == {"appended": 1, "already": 0, "pending": 0, "error": None}
    (row,) = rows_of(data, "2026-W51")
    assert row["closure_id"] == "TCK-A#c1" and row["pr"] == 12 and row["merge_sha"] == "m" * 40
    assert row["close_week"] == "2026-W51" and row["ci_result"]["total"] == 2 and row["final_head_sha"] == "a" * 40
    assert "check_attempts" not in row


def test_second_close_is_idempotent(repo, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    put(repo, record())
    commit_all(repo, "TCK-A: close (#12)")
    append(repo, data)
    before = (data / "2026-W51" / ci.FILE_NAME).read_bytes()
    assert append(repo, data)["already"] == 1
    assert (data / "2026-W51" / ci.FILE_NAME).read_bytes() == before


def test_unmerged_pr_is_pending_then_appended_by_a_later_close(repo, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    put(repo, record())
    commit_all(repo, "TCK-A: close (#12)")
    open_pr = dict(PR, mergedAt=None, mergeCommit=None, mergedBy=None, state="OPEN")
    assert append(repo, data, gh=fake_gh(open_pr, OK_CHECKS))["pending"] == 1
    assert rows_of(data, "2026-W51") == []
    assert append(repo, data, week="2026-W52")["appended"] == 1
    assert rows_of(data, "2026-W52")[0]["close_week"] == "2026-W51"  # catch-up row names the week of the close


def test_closure_dated_after_the_week_being_closed_is_pending(repo, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    put(repo, record(close_ts="2026-12-28T10:00:00Z"), week="2026-W53")
    commit_all(repo, "TCK-A: close (#12)")
    assert append(repo, data)["pending"] == 1


def test_gh_offline_warns_and_appends_nothing(repo, tmp_path_factory, capsys):
    data = tmp_path_factory.mktemp("data")
    put(repo, record())
    commit_all(repo, "TCK-A: close (#12)")
    out = append(repo, data, gh=fake_gh())
    assert out["appended"] == 0 and out["pending"] == 1 and rows_of(data, "2026-W51") == []


def test_unexpected_failure_is_a_warning_in_the_result_never_a_raise(repo, tmp_path_factory, monkeypatch, capsys):
    def boom(*a, **k):
        raise RuntimeError("no main ref")

    monkeypatch.setattr(closure_view, "build_view", boom)
    out = append(repo, tmp_path_factory.mktemp("data"))
    assert out["error"] == "RuntimeError: no main ref" and "WARNING" in capsys.readouterr().err


def test_rows_are_ordered_by_closure_id_with_sorted_keys(repo, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    put(repo, record("TCK-B"))
    put(repo, record("TCK-A"))
    commit_all(repo, "two (#12)")
    append(repo, data)
    lines = (data / "2026-W51" / ci.FILE_NAME).read_text().splitlines()
    assert [json.loads(x)["closure_id"] for x in lines] == ["TCK-A#c1", "TCK-B#c1"]
    assert list(json.loads(lines[0])) == sorted(json.loads(lines[0]))


def test_existing_keys_reads_every_week_and_skips_junk(tmp_path):
    (tmp_path / "2026-W50").mkdir()
    (tmp_path / "2026-W50" / ci.FILE_NAME).write_text('{"closure_id":"X#c1","merge_sha":"s"}\nnot json\n[1]\n')
    assert ci.existing_keys(tmp_path) == {("X#c1", "s")}
