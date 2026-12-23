"""TCK-20260930-NATIVE-PORT-ORCHESTRATOR-BACKSTOP: the post-native-run re-run fails when a gate fails."""
import subprocess
import sys
from pathlib import Path
from tools.agent_working_paths import TICKETS

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "gate_checks"))

import post_native_run_check as pnr  # noqa: E402


def test_missing_ticket_fails_without_running_checkers():
    lines = []
    assert pnr.run("TCK-00000000-DOES-NOT-EXIST", out=lines.append) == 1
    assert lines[0].startswith("FAIL ticket_location")


_STUBBED_FINALIZE = """
import sys
sys.path.insert(0, {tools!r})
sys.path.append({repo!r})
from gate_checks import done_checker_static as d
d.check_ticket_finalized = lambda *a, **k: ("PASS", "stub")
d.check_migration_complete = lambda *a, **k: ("PASS", "stub")
d.check_done_frontmatter_valid = lambda *a, **k: ("PASS", "stub")
d.check_registry_entry_regenerated = lambda *a, **k: ({registry!r}, "stub registry")
d.run_advisory_checks = lambda *a, **k: []
sys.exit(d.main(["--ticket-id", {ticket!r}, "--tier", "hotfix", "--part", "finalize", "--no-record"]))
"""


def _run_backstop_with_no_working_log_row(tmp_path, monkeypatch, registry):
    """The real backstop over the real CLI and the real working_log check, in a scratch repo with a done ticket and
    no working_log row; the other four finalize checks are stubbed."""
    ticket_id = "TCK-99990101-BACKSTOP-FIXTURE"
    ticket = tmp_path / TICKETS / "done" / f"{ticket_id}.md"
    ticket.parent.mkdir(parents=True)
    ticket.write_text("x", encoding="utf-8")
    (tmp_path / TICKETS / "working_log.csv").write_text(
        "timestamp,ticket_id,title,status,summary,artifacts_path\n", encoding="utf-8")
    script = _STUBBED_FINALIZE.format(tools=str(REPO / "tools"), repo=str(REPO), registry=registry, ticket=ticket_id)
    monkeypatch.setattr(pnr, "build_checks", lambda *a, **k: [("done_checker_static", [sys.executable, "-c", script])])
    lines = []
    return pnr.run(ticket_id, repo=tmp_path, out=lines.append, record=False), lines


def test_done_ticket_without_working_log_row_warns_by_name_and_passes(tmp_path, monkeypatch):
    rc, lines = _run_backstop_with_no_working_log_row(tmp_path, monkeypatch, "PASS")
    assert rc == 0, lines
    assert "PASS done_checker_static" in lines
    assert any("working_log_exactly_one_row: WARN " in line for line in lines), lines


def test_still_blocking_condition_fails_the_backstop_by_name(tmp_path, monkeypatch):
    rc, lines = _run_backstop_with_no_working_log_row(tmp_path, monkeypatch, "FAIL")
    assert rc == 1, lines
    assert "FAIL done_checker_static" in lines
    assert any("registry_entry_regenerated: FAIL " in line for line in lines), lines
    assert lines[-1].startswith("RESULT: FAIL") and "done_checker_static" in lines[-1]


def test_cli_exit_code_is_nonzero_on_failure():
    proc = subprocess.run([sys.executable, str(REPO / "tools/gate_checks/post_native_run_check.py"),
                           "--ticket-id", "TCK-00000000-DOES-NOT-EXIST"], capture_output=True, text=True, cwd=REPO)
    assert proc.returncode == 1


def test_passes_for_a_real_closed_ticket():
    lines = []
    assert pnr.run("TCK-20260930-IMPLEMENT-TICKET-PARSE-AND-NONDETERMINISM-FIX", out=lines.append) == 0, lines


def test_find_ticket_finds_a_ticket_in_a_one_level_done_epic_folder(tmp_path):
    nested = tmp_path / TICKETS / "done" / "some-epic-folder" / "TCK-20261003-NESTED.md"
    nested.parent.mkdir(parents=True)
    nested.write_text("x", encoding="utf-8")
    assert pnr.find_ticket("TCK-20261003-NESTED", repo=tmp_path) == nested
    assert pnr.find_ticket("TCK-20261003-ABSENT", repo=tmp_path) is None


def test_find_ticket_prefers_inprogress_and_flat_done_over_a_nested_copy(tmp_path):
    flat = tmp_path / TICKETS / "done" / "TCK-20261003-BOTH.md"
    nested = tmp_path / TICKETS / "done" / "some-epic-folder" / "TCK-20261003-BOTH.md"
    nested.parent.mkdir(parents=True)
    flat.write_text("flat", encoding="utf-8")
    nested.write_text("nested", encoding="utf-8")
    assert pnr.find_ticket("TCK-20261003-BOTH", repo=tmp_path) == flat
