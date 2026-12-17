"""TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS: L1 closure record writer. Every test uses tmp_path."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (REPO_ROOT, REPO_ROOT / "tools", REPO_ROOT / "tools" / "agent-monitoring"):
    sys.path.insert(0, str(_p))

import closure_record as cr  # noqa: E402

NOW = datetime(2026, 12, 17, 10, 0, 0, tzinfo=timezone.utc)  # 2026-W51


def _write(tmp_path, tid="TCK-A", **kw):
    return cr.write_for_close(tid, "standard", "hand", root=tmp_path, now=kw.pop("now", NOW), **kw)


def _week_data(tmp_path, week, name, rows):
    d = tmp_path / "data" / week
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_write_creates_one_file_and_refuses_the_second(tmp_path):
    assert _write(tmp_path) == cr.WRITTEN
    files = cr.find_for_ticket(tmp_path, "TCK-A")
    assert [p.parent.name for p in files] == ["2026-W51"]
    rec = json.loads(files[0].read_text())
    assert rec["schema"] == 1 and rec["closure_id"] == "TCK-A#c1" and rec["writer"] == "hand"
    assert rec["close_ts"] == "2026-12-17T10:00:00Z" and rec["supersedes"] is None
    assert _write(tmp_path) == cr.EXISTS
    assert len(cr.find_for_ticket(tmp_path, "TCK-A")) == 1


def test_second_close_in_another_week_is_exists_and_writes_no_file(tmp_path):
    assert _write(tmp_path, now=datetime(2026, 12, 10, 10, tzinfo=timezone.utc)) == cr.WRITTEN
    assert _write(tmp_path) == cr.EXISTS
    assert sorted(p.name for p in (tmp_path / cr.CLOSURES_DIR).iterdir()) == ["2026-W50"]


def test_create_only_race_is_exists(tmp_path):
    final = tmp_path / "x" / "t.c1.json"
    assert cr._create_only(final, b"{}") == cr.WRITTEN
    assert cr._create_only(final, b"other") == cr.EXISTS
    assert final.read_bytes() == b"{}"
    assert [p.name for p in final.parent.iterdir()] == ["t.c1.json"]  # no tmp left behind


@pytest.mark.parametrize("tid", ["", "../x", "a/b", "TCK A", ".hidden"])
def test_unusable_ticket_id_writes_nothing(tmp_path, tid, capsys):
    assert _write(tmp_path, tid=tid) == cr.FAILED
    assert not (tmp_path / cr.CLOSURES_DIR).exists()
    assert "WARNING" in capsys.readouterr().err


def test_unknown_writer_is_failed(tmp_path):
    assert cr.write_for_close("TCK-A", "standard", "bot", root=tmp_path, now=NOW) == cr.FAILED


def test_week_boundary_uses_the_iso_week_of_close_ts(tmp_path):
    assert _write(tmp_path, "TCK-A", now=datetime(2026, 12, 20, 23, 59, 59, tzinfo=timezone.utc)) == cr.WRITTEN
    assert _write(tmp_path, "TCK-B", now=datetime(2026, 12, 21, 0, 0, 0, tzinfo=timezone.utc)) == cr.WRITTEN
    assert cr.find_for_ticket(tmp_path, "TCK-A")[0].parent.name == "2026-W51"
    assert cr.find_for_ticket(tmp_path, "TCK-B")[0].parent.name == "2026-W52"


def test_failure_inside_the_writer_warns_and_never_raises(tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(cr, "_create_only", boom)
    assert _write(tmp_path) == cr.FAILED
    assert "disk full" in capsys.readouterr().err


def test_read_only_directory_is_failed_not_raised(tmp_path):
    (tmp_path / "agent-working").write_text("a file where a directory is needed")
    assert _write(tmp_path) == cr.FAILED


def test_merge_base_unavailable_leaves_base_sha_null(tmp_path):
    _write(tmp_path)  # tmp_path is not a git checkout
    assert json.loads(cr.find_for_ticket(tmp_path, "TCK-A")[0].read_text())["base_sha"] is None


def test_session_ids_and_run_ids_are_sorted_and_deduplicated(tmp_path):
    _write(tmp_path, session_ids=["s2", "s1", "s1", ""], run_ids=["r2", "r1", "r2"])
    rec = json.loads(cr.find_for_ticket(tmp_path, "TCK-A")[0].read_text())
    assert rec["session_ids"] == ["s1", "s2"] and rec["run_ids"] == ["r1", "r2"]
    assert sorted(rec["seat_roles"]) == ["s1", "s2"]


def test_no_session_id_is_an_empty_list(tmp_path):
    _write(tmp_path)
    rec = json.loads(cr.find_for_ticket(tmp_path, "TCK-A")[0].read_text())
    assert rec["session_ids"] == [] and rec["seat_roles"] == {}


def test_approval_refs_are_shape_checked_only_sorted_and_deduplicated(tmp_path):
    _write(tmp_path, approval_refs=["1045#7", "715#3", "1045#7", "nope", "12#", "#4"])
    rec = json.loads(cr.find_for_ticket(tmp_path, "TCK-A")[0].read_text())
    assert rec["approval_refs_cited"] == ["1045#7", "715#3"]


@pytest.mark.parametrize("ref,expected", [("715#6553765401", (715, 6553765401)), ("715", None), ("a#1", None),
                                          (None, None), (5, None)])
def test_parse_approval_ref(ref, expected):
    assert cr.parse_approval_ref(ref) == expected


def test_find_for_ticket_does_not_match_a_longer_ticket_id(tmp_path):
    _write(tmp_path, "TCK-A")
    _write(tmp_path, "TCK-A-LONGER")
    assert [p.name for p in cr.find_for_ticket(tmp_path, "TCK-A")] == ["TCK-A.c1.json"]


# R2: verdicts and outcomes across all weeks, latest outcome per id

def test_gate_verdict_in_week_a_outcome_in_week_b_close_in_week_b(tmp_path):
    data = tmp_path / "data"
    _week_data(tmp_path, "2026-W50", "gate_verdicts.jsonl",
               [{"gate_verdict_id": "g1", "ticket_id": "TCK-A", "gate_id": "plan", "verdict": "NEEDS_CHANGES", "ts": "t1"},
                {"gate_verdict_id": "g9", "ticket_id": "TCK-OTHER", "gate_id": "plan", "verdict": "PASS"}])
    _week_data(tmp_path, "2026-W51", "gate_verdicts.jsonl",
               [{"gate_verdict_id": "g1", "row_kind": "outcome", "outcome": "stopped", "ts": "2026-12-14T00:00:00Z"},
                {"gate_verdict_id": "g1", "row_kind": "outcome", "outcome": "overridden", "ts": "2026-12-15T00:00:00Z"},
                {"not": "a verdict"}])
    assert _write(tmp_path, data_root=data) == cr.WRITTEN
    rec = json.loads(cr.find_for_ticket(tmp_path, "TCK-A")[0].read_text())
    assert rec["gate_verdicts"] == [{"gate_verdict_id": "g1", "gate_id": "plan", "verdict": "NEEDS_CHANGES",
                                     "outcome": "overridden"}]


def test_verdict_without_outcome_has_null_outcome(tmp_path):
    _week_data(tmp_path, "2026-W51", "gate_verdicts.jsonl",
               [{"gate_verdict_id": "g1", "ticket_id": "TCK-A", "gate_id": "x", "verdict": "PASS"}])
    assert cr.collect_gate_verdicts("TCK-A", tmp_path / "data")[0]["outcome"] is None


# R3 / reader

def test_parse_record_and_read_records_skip_the_unusable(tmp_path):
    _write(tmp_path)
    d = tmp_path / cr.CLOSURES_DIR / "2026-W51"
    (d / "junk.json").write_text("{nope")
    (d / "arr.json").write_text("[]")
    (d / "future.json").write_text(json.dumps({"schema": 2, "closure_id": "x"}))
    (d / ".TCK-A.c1.json.1.tmp").write_text("partial")
    records, skipped = cr.read_records(tmp_path)
    assert [r["closure_id"] for r in records] == ["TCK-A#c1"] and skipped == 3
    assert cr.read_records(tmp_path / "missing") == ([], 0)
    assert cr.parse_record("not json") is None
