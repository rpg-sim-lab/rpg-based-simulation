"""The retro's Gate Failure Breakdown reads the gate ledger (TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_MON = Path(__file__).resolve().parents[2] / "tools" / "agent-monitoring"
if str(_MON) not in sys.path:
    sys.path.insert(0, str(_MON))

import gate_ledger  # noqa: E402
import generate_retro  # noqa: E402

WEEK = "2026-W42"
_TS = "2026-10-13T08:00:00Z"


def _row(vid, *, blocking, verdict=None, ticket="TCK-1", gate="Finalize:g", subs=None, reasons=None, ts=_TS):
    row = {"ts": ts, "gate_verdict_id": vid, "execution_mode": "hand", "ticket_id": ticket, "gate_id": gate,
           "gate_type": "static_check", "verdict": verdict or ("FAIL" if blocking else "PASS"), "blocking": blocking,
           "inputs_ref": {"cmd_sha": vid}}
    if subs is not None:
        row["sub_results"] = subs
    if reasons is not None:
        row["sub_reasons"] = reasons
    return row


def _run(status="DONE"):
    return {"run_id": "A", "ticket_id": "A", "start_ts": _TS, "end_ts": _TS, "workflow": "implement-ticket", "tier": "standard",
            "final_status": status, "agent_count": 2, "execution_mode": "hand", "duration_s": 60}


def _section(rows, runs, monkeypatch, tmp_path):
    data = tmp_path / "data"
    (data / "2026-W41").mkdir(parents=True)
    (data / "2026-W42").mkdir()
    (data / "2026-W41" / "gate_verdicts.jsonl").write_text(json.dumps(_row("z", blocking=False, ts="2026-10-05T08:00:00Z")) + "\n")
    (data / "2026-W42" / "gate_verdicts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    monkeypatch.setattr(generate_retro, "DEFAULT_TOOLS_FILE", data)
    text = generate_retro.generate(runs, [], WEEK, week_str=WEEK, gate_breakdown=generate_retro._gate_breakdown(WEEK))
    return text.split("## Gate Failure Breakdown", 1)[1].split("\n## ", 1)[0]


_REG = {"finalize.registry_entry_regenerated": "FAIL", "finalize.ticket_finalized": "PASS"}


def test_blocking_fails_are_listed_per_gate_sub_check_and_reason(monkeypatch, tmp_path):
    rows = [_row("a", blocking=True, subs=_REG, reasons={"finalize.registry_entry_regenerated": "ticket_not_staged"}),
            _row("b", blocking=True, ticket="TCK-2", subs=_REG, reasons={"finalize.registry_entry_regenerated": "ticket_not_staged"}),
            _row("c", blocking=True, ticket="TCK-3", subs=_REG, reasons={"finalize.registry_entry_regenerated": "registry_stale_on_disk"})]
    section = _section(rows, [_run()], monkeypatch, tmp_path)
    assert "Blocking FAIL verdicts in the gate ledger: 3 of 3" in section
    assert "| Finalize:g | finalize.registry_entry_regenerated | ticket_not_staged | 2 |" in section
    assert "| Finalize:g | finalize.registry_entry_regenerated | registry_stale_on_disk | 1 |" in section
    assert "No gate failures" not in section


def test_only_non_blocking_fails_show_as_findings_never_as_no_gate_failures(monkeypatch, tmp_path):
    rows = [_row("a", blocking=False, verdict="FAIL", subs={"finalize.working_log_exactly_one_row": "WARN"}),
            _row("b", blocking=False, verdict="FAIL", ticket="TCK-2", subs={"precheck.ticket_location": "FAIL"}),
            _row("c", blocking=False, ticket="TCK-3")]
    section = _section(rows, [_run()], monkeypatch, tmp_path)
    assert "Non-blocking FAIL findings: 2 verdict rows" in section
    assert "Blocking FAIL verdicts" not in section
    assert "No gate failures" not in section


def test_no_fail_rows_and_no_failed_runs_may_say_no_gate_failures(monkeypatch, tmp_path):
    section = _section([_row("a", blocking=False)], [_run()], monkeypatch, tmp_path)
    assert "No gate failures this period" in section


def test_non_done_runs_without_a_ledger_fail_show_the_run_status_line_not_no_gate_failures(monkeypatch, tmp_path):
    section = _section([_row("a", blocking=False)], [_run("BLOCKED")], monkeypatch, tmp_path)
    assert "Runs that ended in a gate failure (run status)" in section
    assert "No gate failures" not in section


def test_a_block_fixed_and_rerun_to_pass_counts_one_block_and_zero_unresolved():
    rows = [_row("a", blocking=True, subs=_REG, ts="2026-10-13T08:00:00Z"),
            _row("b", blocking=False, subs={"finalize.registry_entry_regenerated": "PASS"}, ts="2026-10-13T09:00:00Z")]
    b = gate_ledger.blocking_breakdown(rows, WEEK)
    assert (b["blocking"], b["unresolved"], b["findings"]) == (1, 0, 0)


def test_a_block_with_no_failing_part_is_still_counted_and_labelled():
    b = gate_ledger.blocking_breakdown([_row("a", blocking=True)], WEEK)
    assert b["blocking"] == 1 and b["parts"][0]["sub_check"] == "(no failing part recorded)"


def test_no_ledger_window_keeps_the_run_status_table_labelled(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_retro, "DEFAULT_TOOLS_FILE", tmp_path / "empty")
    assert generate_retro._gate_breakdown(WEEK) is None
    text = generate_retro.generate([_run("BLOCKED")], [], WEEK, week_str=WEEK, gate_breakdown=None)
    assert "| Gate | Count | % of runs |" in text and "Blocking FAIL verdicts" not in text
