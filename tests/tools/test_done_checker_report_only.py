"""TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY: five bookkeeping close checks report WARN instead of
failing, and the gate ledger keeps the real result. Every test runs in a scratch cwd."""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tools" / "agent-monitoring"))

import gate_ledger  # noqa: E402
import gate_verdicts  # noqa: E402
from gate_checks import gate_cli  # noqa: E402

dcs = importlib.import_module("gate_checks.done_checker_static")

PRECHECK = {
    "staging_artifacts_complete": "check_staging_artifacts_complete",
    "data_runs_clean": "check_data_runs_clean",
    "ticket_location": "check_ticket_location",
    "working_log_no_row_yet": "check_working_log_no_row_yet",
    "frontmatter_valid": "check_frontmatter_valid",
    "ticket_field_values_valid": "check_ticket_field_values_valid",
    "docs_to_update_coverage": "check_docs_to_update_coverage",
    "temporal_week_consistency": "check_temporal_week_consistency",
}
FINALIZE = {
    "migration_complete": "check_migration_complete",
    "ticket_finalized": "check_ticket_finalized",
    "working_log_exactly_one_row": "check_working_log_exactly_one_row",
    "registry_entry_regenerated": "check_registry_entry_regenerated",
}


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    """A scratch cwd with recording switched on (the autouse conftest guard is lifted)."""
    monkeypatch.delenv(gate_verdicts.ENV_NO_RECORD, raising=False)
    monkeypatch.delenv(gate_verdicts.ENV_EXECUTION_MODE, raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(dcs, "run_advisory_checks", lambda *a, **k: [])
    return tmp_path


def _stub(monkeypatch, part: str, results: dict | None = None) -> None:
    """Every check of `part` passes except those in `results`. For the precheck the ticket is still open."""
    results = results or {}
    for condition, name in (PRECHECK if part == "precheck" else FINALIZE).items():
        result = results.get(condition, ("PASS", "ok"))
        monkeypatch.setattr(dcs, name, lambda *a, _r=result, **k: _r)
    if part == "precheck":
        monkeypatch.setattr(dcs, "check_ticket_finalized", lambda *a, **k: ("FAIL", "open"))


def _rows(root: Path) -> list[dict]:
    rows = []
    for shard in sorted((root / AGENT_MONITORING / "data").glob("*/*.gate_verdicts.jsonl")):
        rows.extend(json.loads(line) for line in shard.read_text().splitlines() if line.strip())
    return rows


def _main(part: str) -> int:
    return dcs.main(["--ticket-id", "TCK-1", "--tier", "standard", "--part", part])


def _aggregate(part: str) -> list[dict]:
    if part == "precheck":
        return dcs.run_static_precheck("TCK-1", "standard", None)
    return dcs.run_finalize_selfcheck("TCK-1", "standard")


@pytest.mark.parametrize("part,condition", [
    ("precheck", "working_log_no_row_yet"),
    ("precheck", "docs_to_update_coverage"),
    ("precheck", "staging_artifacts_complete"),
    ("finalize", "working_log_exactly_one_row"),
    ("finalize", "migration_complete"),
])
def test_each_report_only_fail_warns_closes_and_is_recorded(scratch, monkeypatch, capsys, part, condition):
    _stub(monkeypatch, part, {condition: ("FAIL", "the evidence")})
    assert _main(part) == 0
    out = capsys.readouterr().out
    assert f"{condition}: WARN — REPORTED, not failed: the evidence" in out and "RESULT: PASS" in out
    (row,) = _rows(scratch)  # main() writes its part row and no extra report_only row
    assert row["sub_results"][f"{part}.{condition}"] == "WARN"
    assert (row["verdict"], row["blocking"]) == ("FAIL", False)
    assert gate_ledger.report_only_findings(row) == [condition]


def test_the_five_names_are_the_report_only_set():
    assert gate_verdicts.REPORT_ONLY_CONDITIONS == {
        "working_log_no_row_yet", "working_log_exactly_one_row", "docs_to_update_coverage",
        "staging_artifacts_complete", "migration_complete",
    }


def test_blocking_condition_still_fails_beside_a_report_only_one(scratch, monkeypatch):
    _stub(monkeypatch, "precheck", {"frontmatter_valid": ("FAIL", "bad"), "working_log_no_row_yet": ("FAIL", "dup")})
    assert _main("precheck") == 1
    (row,) = _rows(scratch)
    assert (row["verdict"], row["blocking"]) == ("FAIL", True)
    assert row["sub_results"]["precheck.frontmatter_valid"] == "FAIL"
    assert row["sub_results"]["precheck.working_log_no_row_yet"] == "WARN"


@pytest.mark.parametrize("part,condition,gate_id", [
    ("precheck", "docs_to_update_coverage", "Verify:done_checker_static.report_only"),
    ("finalize", "migration_complete", "Finalize:done_checker_static.report_only"),
])
def test_aggregate_called_directly_writes_one_report_only_row(scratch, monkeypatch, capsys, part, condition, gate_id):
    _stub(monkeypatch, part, {condition: ("FAIL", "e")})
    results = _aggregate(part)
    assert capsys.readouterr().out == ""  # the pipeline parses stdout as JSON
    assert {r["condition"]: r["status"] for r in results}[condition] == "WARN"
    (row,) = _rows(scratch)
    assert (row["gate_id"], row["verdict"], row["blocking"], row["ticket_id"]) == (gate_id, "FAIL", False, "TCK-1")
    assert row["sub_results"] == {f"{part}.{condition}": "WARN"}


@pytest.mark.parametrize("part", ["precheck", "finalize"])
def test_aggregate_with_no_warning_writes_nothing(scratch, monkeypatch, part):
    _stub(monkeypatch, part)
    _aggregate(part)
    assert _rows(scratch) == []


@pytest.mark.parametrize("broken", ["raises", "write_fails"])
def test_a_failed_ledger_write_leaves_the_results_unchanged(scratch, monkeypatch, capsys, broken):
    _stub(monkeypatch, "finalize", {"migration_complete": ("FAIL", "e")})
    expected = dcs.run_finalize_selfcheck("TCK-1", "standard", record_report_only=False)
    if broken == "raises":
        def boom(**kwargs):
            raise OSError("disk full")
        monkeypatch.setattr(dcs.gate_verdicts, "record_gate_verdict", boom)
    else:
        monkeypatch.setattr(dcs.gate_verdicts, "write_line", lambda *a, **k: False)
    assert dcs.run_finalize_selfcheck("TCK-1", "standard") == expected
    captured = capsys.readouterr()
    assert captured.out == "" and "WARNING" in captured.err


def test_pipeline_finalize_site_prints_only_the_json_line(scratch, monkeypatch, capsys):
    _stub(monkeypatch, "finalize", {"working_log_exactly_one_row": ("FAIL", "e")})
    gate_cli.main(["finalize_selfcheck", "--ticket-id", "TCK-1", "--tier", "standard"])
    (line,) = capsys.readouterr().out.splitlines()
    results = json.loads(line.removeprefix("FINALIZE_CHECK_JSON:"))
    assert [r for r in results if r["status"] == "FAIL"] == []
    assert len(_rows(scratch)) == 1


def test_downgraded_row_keeps_its_reason_class_in_the_ledger(scratch, monkeypatch):
    _stub(monkeypatch, "finalize", {"migration_complete": dcs._fail("e", "stored_artifacts_missing")})
    assert _main("finalize") == 0
    _aggregate("finalize")
    assert [r["sub_reasons"] for r in _rows(scratch)] == [
        {"finalize.migration_complete": "stored_artifacts_missing"}] * 2


def test_data_runs_clean_warn_is_recorded_and_is_not_a_report_only_finding(scratch, monkeypatch):
    _stub(monkeypatch, "precheck", {"data_runs_clean": ("WARN", "leftover")})
    assert _main("precheck") == 0
    (row,) = _rows(scratch)  # before WARN was a sub-result value this row was rejected and dropped
    assert (row["verdict"], row["blocking"]) == ("PASS", False)
    assert gate_ledger.report_only_findings(row) == []


def test_ledger_list_marks_report_only_rows_and_unresolved_omits_them(scratch, monkeypatch, capsys):
    _stub(monkeypatch, "precheck", {"working_log_no_row_yet": ("FAIL", "e")})
    _main("precheck")
    capsys.readouterr()
    assert gate_ledger.main(["list"]) == 0
    assert "report_only=working_log_no_row_yet" in capsys.readouterr().out
    assert gate_ledger.main(["list", "--unresolved"]) == 0
    assert capsys.readouterr().out == ""


def _verdict(blocking: bool, ts: str, cmd: str, status: str) -> dict:
    return gate_verdicts.build_record(
        gate_id="cli:done_checker_static", gate_type="static_check", verdict="FAIL", blocking=blocking,
        ticket_id="TCK-1", inputs_ref={"cmd_sha": cmd}, execution_mode="hand", now=ts,
        sub_results={"precheck.working_log_no_row_yet": status})


def test_warn_only_row_does_not_hide_a_later_real_block():
    old = _verdict(True, "2026-12-01T00:00:00Z", "a", "FAIL")
    warn = _verdict(False, "2026-12-02T00:00:00Z", "b", "WARN")
    later = _verdict(True, "2026-12-03T00:00:00Z", "c", "FAIL")
    view = gate_ledger.resolved_view([old, warn, later])
    assert [v["gate_verdict_id"] for v in gate_ledger.unresolved(view)] == [later["gate_verdict_id"]]
    assert view[0]["outcome"] == "fixed_and_rerun"  # accepted: the block now only warns; not a repair


def test_done_checker_card_states_how_to_write_a_warn():
    card = (REPO_ROOT / ".claude" / "agents" / "done-checker.md").read_text(encoding="utf-8")
    assert '"PASS"|"FAIL"|"NA"|"WARN"' in card
    assert "WARN (report-only): <the script's evidence>" in card and "Never add it to `failing_items`" in card
