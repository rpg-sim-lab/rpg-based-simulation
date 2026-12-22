"""The working-log read view: CSV rows plus pending shard rows (TCK-20261220-WORKING-LOG-DERIVED).

A closed ticket's row stays in a per-batch shard until its week closes, so every reader moved to
`read_working_log_rows()` is checked here with a row that exists only in a shard.
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING, TICKETS

_TOOLS = Path(__file__).resolve().parents[2] / "tools"
for _p in (_TOOLS, _TOOLS / "agent-monitoring"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import epic_staleness_check  # noqa: E402
import working_log_writer  # noqa: E402
from ticket_stats_report import compute_velocity  # noqa: E402
from validate_working_log import run_validation  # noqa: E402



def _load_knowledge_search():
    """The real module under a private name: other test files put a mock in `sys.modules["knowledge_search"]`."""
    spec = importlib.util.spec_from_file_location("knowledge_search_read_view", _TOOLS / "knowledge_search.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


knowledge_search = _load_knowledge_search()

_HEADER = "timestamp,ticket_id,title,status,summary,artifacts_path\n"


def _row(ticket_id: str, timestamp: str = "2026-07-06T00:00:00Z", summary: str = "s") -> dict:
    return {"timestamp": timestamp, "ticket_id": ticket_id, "title": "T", "status": "DONE",
            "summary": summary, "artifacts_path": "none"}


def _paths(root: Path) -> tuple[Path, Path]:
    return root / TICKETS / "working_log.csv", root / AGENT_MONITORING / "data"


def _write_csv(root: Path, *rows: dict) -> Path:
    csv_path = _paths(root)[0]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    out = io.StringIO()
    writer = csv.DictWriter(out, list(_row("x")), lineterminator="\n")
    writer.writerows(rows)
    csv_path.write_text(_HEADER + out.getvalue(), encoding="utf-8")
    return csv_path


def _write_shard(root: Path, *rows: dict, batch: str = "batch") -> Path:
    shard = _paths(root)[1] / "2026-W28" / f"{batch}.working_log.jsonl"
    shard.parent.mkdir(parents=True, exist_ok=True)
    shard.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return shard


def _view(root: Path) -> list:
    return working_log_writer.read_working_log_rows(*_paths(root))


def test_view_is_csv_rows_then_shard_rows_and_does_not_write(tmp_path):
    csv_path = _write_csv(tmp_path, _row("TCK-A"))
    shard = _write_shard(tmp_path, _row("TCK-B"))
    before = csv_path.read_bytes(), shard.read_bytes()

    assert [r["ticket_id"] for r in _view(tmp_path)] == ["TCK-A", "TCK-B"]
    assert (csv_path.read_bytes(), shard.read_bytes()) == before


def test_view_returns_a_row_held_by_csv_and_shard_once(tmp_path):
    _write_csv(tmp_path, _row("TCK-A"))
    _write_shard(tmp_path, _row("TCK-A"))
    _write_shard(tmp_path, _row("TCK-A"), batch="other")

    assert _view(tmp_path) == [_row("TCK-A")]


def test_view_keeps_both_rows_of_a_reopened_ticket(tmp_path):
    second = _row("TCK-A", "2026-07-08T00:00:00Z", "reopened")
    _write_csv(tmp_path, _row("TCK-A"))
    _write_shard(tmp_path, second)

    assert _view(tmp_path) == [_row("TCK-A"), second]


def test_view_leaves_out_a_voided_row(tmp_path):
    void = {"row_kind": "void", "timestamp": "2026-07-07T00:00:00Z", "ticket_id": "TCK-A",
            "reason": "never shipped", "voided_by": "test"}
    _write_csv(tmp_path)
    _write_shard(tmp_path, _row("TCK-A"), void)

    assert _view(tmp_path) == []


def test_view_of_an_explicit_csv_without_data_root_reads_no_shard(tmp_path):
    csv_path = _write_csv(tmp_path, _row("TCK-A"))
    _write_shard(tmp_path, _row("TCK-B"))

    assert working_log_writer.read_working_log_rows(csv_path) == [_row("TCK-A")]


def test_export_prints_shard_rows_as_csv(tmp_path, monkeypatch, capsys):
    csv_path = _write_csv(tmp_path, _row("TCK-A"))
    _write_shard(tmp_path, _row("TCK-B", summary="has, a comma"))
    monkeypatch.setattr(working_log_writer, "_WORKING_LOG_PATH", csv_path)
    monkeypatch.setattr(working_log_writer, "_DEFAULT_DATA_ROOT", _paths(tmp_path)[1])

    working_log_writer.main(["--export"])

    exported = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert exported == [_row("TCK-A"), _row("TCK-B", summary="has, a comma")]


def test_knowledge_search_indexes_a_shard_only_row(tmp_path):
    _write_csv(tmp_path)
    shard = _write_shard(tmp_path, _row("TCK-B", summary="only in the shard"))

    docs = [d for d in knowledge_search._collect_corpus(tmp_path) if d["source_type"] == "working_log"]

    assert [(d["id"], d["path"]) for d in docs] == [("TCK-B", str(shard))]


def test_a_new_shard_makes_the_knowledge_index_stale(tmp_path, monkeypatch):
    _write_csv(tmp_path, _row("TCK-A"))
    monkeypatch.chdir(tmp_path)
    db = tmp_path / "index" / "knowledge.db"
    db.parent.mkdir()
    knowledge_search._write_manifest(knowledge_search._collect_corpus(Path(".")), db)
    assert knowledge_search.index_staleness(db, Path(".")) is None

    _write_shard(tmp_path, _row("TCK-B"))

    assert knowledge_search.index_staleness(db, Path(".")) == {"changed": 0, "new": 1, "removed": 0}

    knowledge_search._write_manifest(knowledge_search._collect_corpus(Path(".")), db)
    assert knowledge_search.index_staleness(db, Path(".")) is None


def test_velocity_counts_a_shard_only_row(tmp_path):
    _write_csv(tmp_path, _row("TCK-A"))
    _write_shard(tmp_path, _row("TCK-B"))

    assert compute_velocity(tmp_path)["by_day"] == {"2026-07-06": 2}


def test_velocity_counts_shard_rows_when_there_is_no_csv(tmp_path):
    _write_shard(tmp_path, _row("TCK-B"))

    assert compute_velocity(tmp_path)["by_day"] == {"2026-07-06": 1}


def test_epic_staleness_sees_child_activity_from_a_shard_only_row(tmp_path):
    csv_path = _write_csv(tmp_path)
    _write_shard(tmp_path, _row("TCK-20260701-CHILD"))

    rows = epic_staleness_check._read_working_log_rows(csv_path, _paths(tmp_path)[1])
    most_recent = epic_staleness_check.resolve_child_activity(["TCK-20260701-CHILD"], rows, [])

    assert most_recent == datetime(2026, 7, 6, tzinfo=timezone.utc)


@pytest.mark.parametrize("with_data_root, missing", [(True, False), (False, True)])
def test_done_ticket_coverage_counts_a_shard_only_row(tmp_path, with_data_root, missing):
    csv_path = _write_csv(tmp_path)
    _write_shard(tmp_path, _row("TCK-B"))
    done_dir = tmp_path / TICKETS / "done"
    done_dir.mkdir(parents=True)
    (done_dir / "TCK-B.md").write_text("x", encoding="utf-8")

    result = run_validation(csv_path, done_dir, _paths(tmp_path)[1] if with_data_root else None)

    assert any("TCK-B" in e for e in result["errors"]) is missing
