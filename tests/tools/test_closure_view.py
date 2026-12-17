"""TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS: L2 closure view. gh is faked; git runs in a tmp repo."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (REPO_ROOT, REPO_ROOT / "tools", REPO_ROOT / "tools" / "agent-monitoring"):
    sys.path.insert(0, str(_p))

import closure_record as cr  # noqa: E402
import closure_view as cv  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools.agent_working_paths import TICKETS  # noqa: E402
from closure_support import CommandResult, HEAD, OK_CHECKS, PR, commit_all, fake_gh, git, put, record  # noqa: E402

@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "main")
    return tmp_path


def merged_repo(repo, rec):
    put(repo, rec)
    commit_all(repo, "TCK-A: close (#12)")


def row_of(rows, cid="TCK-A#c1"):
    return next(r for r in rows if r["closure_id"] == cid)


def test_full_chain_has_every_link(repo):
    merged_repo(repo, record(refs=["715#5"]))
    gh = fake_gh(PR, OK_CHECKS, {5: {"issue_url": "https://api.github.com/repos/o/r/issues/715"}})
    row = row_of(cv.build_view(repo, main_ref="main", run_command=gh))
    assert row["pr"] == 12 and row["merged_by"] == "owner" and row["review_ids"] == ["R1", "R2"]
    assert row["ci"] == {"total": 2, "success": 2, "failure": 0, "pending": 0}
    assert all(row["links"].values()) and row["missing"] == []
    assert row["decision_basis"] == ["approval", "merge", "review"]


def test_build_twice_is_byte_identical_and_input_order_does_not_matter(repo):
    merged_repo(repo, record())
    gh = fake_gh(PR, OK_CHECKS)
    a = cv.render_jsonl(cv.build_view(repo, main_ref="main", run_command=gh))
    b = cv.render_jsonl(cv.build_view(repo, main_ref="main", run_command=gh))
    assert a == b and a.endswith("\n")
    reordered = dict(reversed(list(PR.items())))
    assert cv.render_jsonl(cv.build_view(repo, main_ref="main", run_command=fake_gh(reordered, OK_CHECKS))) == a


# R1: approvals are resolved, not trusted

def test_approval_wrong_issue_and_404_are_unresolved_and_do_not_count(repo):
    merged_repo(repo, record(refs=["715#5", "715#6", "715#7"]))
    comments = {5: {"issue_url": "https://api.github.com/repos/o/r/issues/715"},
                6: {"issue_url": "https://api.github.com/repos/o/r/issues/999"}}
    gh = fake_gh(dict(PR, mergedBy=None, reviews=[]), OK_CHECKS, comments)
    row = row_of(cv.build_view(repo, main_ref="main", run_command=gh))
    unresolved = {m["ref"]: m["detail"] for m in row["missing"] if m["reason"] == "approval_unresolved"}
    assert unresolved == {"715#6": "issue_mismatch", "715#7": "not_found_or_unreadable"}
    assert row["decision_basis"] == ["approval"]  # only the resolved one


def test_only_unresolved_approvals_leave_the_decision_link_false(repo):
    merged_repo(repo, record(refs=["715#6"]))
    gh = fake_gh(dict(PR, mergedBy=None, reviews=[]), OK_CHECKS, {})
    row = row_of(cv.build_view(repo, main_ref="main", run_command=gh))
    assert row["links"]["decision"] is False and row["decision_basis"] == []


def test_resolve_approval_bad_shape_makes_no_call():
    calls = []
    out = cv.resolve_approval(fake_gh(calls=calls), "garbage")
    assert out["reason"] == "bad_shape" and not out["exists"] and calls == []


# R3: duplicate records

def test_two_records_for_one_closure_is_duplicate_record_naming_paths(repo):
    put(repo, record(), week="2026-W50")
    put(repo, record(), week="2026-W51")
    commit_all(repo, "TCK-A: close (#12)")
    row = row_of(cv.build_view(repo, main_ref="main", run_command=fake_gh(PR, OK_CHECKS)))
    dup = [m for m in row["missing"] if m["reason"] == "duplicate_record"]
    assert len(dup) == 1 and len(dup[0]["paths"]) == 2 and len(row["l1_paths"]) == 2


# gh and git failure modes

def test_gh_unavailable_is_named_never_read_as_no_checks(repo):
    merged_repo(repo, record())
    row = row_of(cv.build_view(repo, main_ref="main", run_command=fake_gh()))
    assert {"link": "pr", "reason": "gh_unavailable"} in row["missing"]
    assert row["ci"] is None and row["links"]["ci"] is False


def test_pr_ok_but_check_runs_unreadable_is_ci_gh_unavailable(repo):
    merged_repo(repo, record())
    row = row_of(cv.build_view(repo, main_ref="main", run_command=fake_gh(PR)))
    assert {"link": "ci", "reason": "gh_unavailable"} in row["missing"] and row["links"]["pr"] is True


def test_subject_without_pr_number_is_no_pr(repo):
    put(repo, record())
    commit_all(repo, "TCK-A: close, no number")
    row = row_of(cv.build_view(repo, main_ref="main", run_command=fake_gh(PR, OK_CHECKS)))
    assert row["pr"] is None and {"link": "pr", "reason": "no_pr"} in row["missing"]


def test_two_closes_in_one_pr_make_one_pr_view_call(repo):
    put(repo, record("TCK-A"))
    put(repo, record("TCK-B"))
    commit_all(repo, "two closes (#12)")
    calls = []
    rows = cv.build_view(repo, main_ref="main", run_command=fake_gh(PR, OK_CHECKS, calls=calls))
    assert [r["closure_id"] for r in rows] == ["TCK-A#c1", "TCK-B#c1"]
    assert sum("pr view" in c for c in calls) == 1


def test_ci_summary_pages_and_failures():
    checks = [{"status": "completed", "conclusion": "success"}] * 100 + [
        {"status": "completed", "conclusion": "failure"}, {"status": "in_progress", "conclusion": None},
        {"status": "completed", "conclusion": "neutral"}]
    out, err = cv.ci_summary(fake_gh(checks=checks), HEAD)
    assert err is None and out == {"total": 103, "success": 101, "failure": 1, "pending": 1}


def test_ci_summary_nonjson_or_missing_list_is_an_error():
    def run(cmd, timeout=30):
        return CommandResult(0, "not json", "")
    assert cv.ci_summary(run, HEAD)[0] is None


def test_no_token_or_header_appears_in_any_row(repo):
    merged_repo(repo, record())
    text = cv.render_jsonl(cv.build_view(repo, main_ref="main", run_command=fake_gh(PR, OK_CHECKS)))
    assert "ghp_" not in text and "Authorization" not in text and "token" not in text.lower()


# fixture runner, offline

def test_offline_fixture_run_needs_no_gh(repo, tmp_path_factory):
    merged_repo(repo, record())
    fx = tmp_path_factory.mktemp("fx")
    gh_cmd = ["gh", "pr", "view", "12", "--json", "number,state,mergedAt,mergedBy,mergeCommit,headRefOid,reviews,latestReviews"]
    (fx / f"{cv.fixture_key(gh_cmd)}.json").write_text(json.dumps(PR))
    checks = ["gh", "api", f"repos/{{owner}}/{{repo}}/commits/{HEAD}/check-runs?per_page=100&page=1"]
    (fx / f"{cv.fixture_key(checks)}.json").write_text(json.dumps({"check_runs": OK_CHECKS}))
    rows = cv.build_view(repo, main_ref="main", run_command=cv.fixture_runner(fx))
    assert row_of(rows)["ci"]["total"] == 2
    empty = tmp_path_factory.mktemp("empty")
    row = row_of(cv.build_view(repo, main_ref="main", run_command=cv.fixture_runner(empty)))
    assert {"link": "pr", "reason": "no_fixture"} in row["missing"]


def test_fixture_fail_file_is_gh_unavailable(tmp_path):
    cmd = ["gh", "pr", "view", "1"]
    (tmp_path / f"{cv.fixture_key(cmd)}.fail").write_text("")
    assert cv.fixture_runner(tmp_path)(cmd).returncode == 1


# pre-ticket closes and ref reads

def test_close_without_l1_is_listed_with_no_l1(repo):
    (repo / TICKETS).mkdir(parents=True)
    (repo / TICKETS / "working_log.csv").write_text(
        "timestamp,ticket_id\n2026-12-10T00:00:00Z,TCK-OLD\n2026-12-01T00:00:00Z,TCK-ANCIENT\n")
    rows = cv.build_view(repo, main_ref="main", run_command=fake_gh(), unrecorded_since="2026-12-05")
    assert [r["ticket_id"] for r in rows] == ["TCK-OLD"]
    assert rows[0]["missing"] == [{"link": "ticket", "reason": "no_l1"}] and rows[0]["closure_id"] is None


def test_ref_reads_blobs_and_ignores_working_tree_changes(repo):
    merged_repo(repo, record())
    (repo / cr.CLOSURES_DIR / "2026-W51" / "TCK-A.c1.json").unlink()
    rows = cv.build_view(repo, ref="main", main_ref="main", run_command=fake_gh(PR, OK_CHECKS))
    assert [r["closure_id"] for r in rows] == ["TCK-A#c1"]


def test_unknown_schema_file_is_skipped(repo):
    put(repo, record(schema=7))
    assert cv.build_view(repo, main_ref="main", run_command=fake_gh()) == []


# E5

def _row(cid, ts, merged=True, **links):
    base = {"session": True, "ticket": True, "pr": True, "ci": True, "decision": True}
    base.update(links)
    return {"closure_id": cid, "close_ts": ts, "merged_at": "x" if merged else None, "links": base, "missing": []}


def test_e5_takes_first_n_by_close_ts_and_names_each_missing_link():
    rows = [_row("C#c1", "2026-12-03"), _row("A#c1", "2026-12-01", ci=False), _row("B#c1", "2026-12-02"),
            _row("U#c1", "2026-12-01", merged=False), _row("OLD#c1", "2026-11-01")]
    out = cv.e5_chains(rows, "2026-12-01", n=2)
    assert [c["closure_id"] for c in out["chains"]] == ["A#c1", "B#c1"]
    assert out["chains"][0]["missing_links"] == ["ci"] and out["complete"] == 1 and out["share_complete"] == 0.5


def test_e5_with_no_eligible_rows_has_null_share():
    assert cv.e5_chains([], "2026-12-01")["share_complete"] is None


def test_cli_build_writes_out_file_offline(repo, tmp_path_factory, monkeypatch):
    merged_repo(repo, record())
    out = tmp_path_factory.mktemp("o") / "view.jsonl"
    fx = tmp_path_factory.mktemp("fx2")
    monkeypatch.chdir(repo)
    assert cv.main(["build", "--main-ref", "main", "--gh-fixture", str(fx), "--out", str(out)]) == 0
    assert json.loads(out.read_text().splitlines()[0])["closure_id"] == "TCK-A#c1"
