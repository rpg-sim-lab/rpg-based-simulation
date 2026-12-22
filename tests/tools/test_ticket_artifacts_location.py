"""One stable artifacts folder per ticket (TCK-20261220-ARTIFACTS-ONE-LOCATION).

The done checker must be as strict in `stored_artifacts/<ticket>/` as it was in `staging_artifacts/<ticket>/`, so
each planted defect runs against both locations.
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import pytest

from tests.tools.test_done_checker_static import (
    ARTIFACT_FM,
    TICKET_FM,
    _write_artifact_dir,
)
from tools.agent_working_paths import (
    STAGING_ARTIFACTS,
    STORED_ARTIFACTS,
    TICKETS,
    ticket_artifacts_dir,
)
from tools.delivery.pr_render import _investigation_root_cause
from tools.gate_checks import gate_cli
from tools.gate_checks.done_checker_static import (
    CLOSURES_DIR,
    check_docs_to_update_coverage,
    check_frontmatter_valid,
    check_migration_complete,
    check_staging_artifacts_complete,
)
from tools.generate_registry import collect_tickets
from tools.knowledge_search import _collect_corpus

TID = "TCK-FAKE"
CLOSED_DONE = TICKETS / "done" / f"{TID}.md"
CLOSED_IN_FOLDER = TICKETS / "done" / "some-epic" / f"{TID}.md"
CLOSURE_RECORD = CLOSURES_DIR / "2026-W01" / f"{TID}.c1.json"
ROOTS = [STAGING_ARTIFACTS, STORED_ARTIFACTS]


def _git(*args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], check=True, capture_output=True)


def _publish_main() -> None:
    """Commit everything and make it the origin/main the branch starts from."""
    _git("add", "-A")
    _git("commit", "-q", "--allow-empty", "-m", "main")
    _git("update-ref", "refs/remotes/origin/main", "HEAD")


@pytest.fixture(autouse=True)
def _repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _git("init", "-q")
    _publish_main()
    ticket = TICKETS / "inprogress" / f"{TID}.md"
    ticket.parent.mkdir(parents=True)
    ticket.write_text(TICKET_FM.format(ticket_id=TID, tier="standard"), encoding="utf-8")


def test_the_stable_folder_is_used_unless_the_old_one_exists():
    assert ticket_artifacts_dir(TID) == STORED_ARTIFACTS / TID
    (STAGING_ARTIFACTS / TID).mkdir(parents=True)
    assert ticket_artifacts_dir(TID) == STAGING_ARTIFACTS / TID


@pytest.mark.parametrize("root", ROOTS, ids=["staging", "stored"])
def test_complete_and_valid_artifacts_pass(root):
    _write_artifact_dir(root / TID, TID)

    assert check_staging_artifacts_complete(TID, "standard")[0] == "PASS"
    assert check_frontmatter_valid(TID, "standard")[0] == "PASS"


@pytest.mark.parametrize("root", ROOTS, ids=["staging", "stored"])
@pytest.mark.parametrize("planted", ["missing", "blank"])
def test_a_missing_or_blank_artifact_fails(root, planted):
    _write_artifact_dir(root / TID, TID)
    victim = root / TID / "plan.md"
    if planted == "missing":
        victim.unlink()
    else:
        victim.write_text("  \n", encoding="utf-8")

    status, evidence = check_staging_artifacts_complete(TID, "standard")

    assert status == "FAIL"
    assert "plan.md" in evidence and str(root / TID) in evidence


@pytest.mark.parametrize("root", ROOTS, ids=["staging", "stored"])
def test_invalid_artifact_frontmatter_fails(root):
    _write_artifact_dir(root / TID, TID)
    broken = ARTIFACT_FM.format(ticket_id=TID, artifact_type="plan").replace("artifact_type: plan\n", "")
    (root / TID / "plan.md").write_text(broken, encoding="utf-8")

    status, evidence = check_frontmatter_valid(TID, "standard")

    assert status == "FAIL"
    assert "artifact_type" in evidence


def test_no_artifacts_anywhere_fails_and_names_the_stable_folder():
    status, evidence = check_staging_artifacts_complete(TID, "standard")

    assert status == "FAIL"
    assert str(STORED_ARTIFACTS / TID) in evidence


def test_artifacts_split_across_both_folders_fail():
    _write_artifact_dir(STORED_ARTIFACTS / TID, TID)
    (STAGING_ARTIFACTS / TID).mkdir(parents=True)
    (STORED_ARTIFACTS / TID / "plan.md").rename(STAGING_ARTIFACTS / TID / "plan.md")

    status, evidence = check_staging_artifacts_complete(TID, "standard")

    assert status == "FAIL"
    assert "investigation.md" in evidence


def test_artifacts_written_in_the_stable_folder_need_no_move():
    _write_artifact_dir(STORED_ARTIFACTS / TID, TID)

    assert check_migration_complete(TID, "standard")[0] == "PASS"


def test_rollback_the_old_staging_then_move_flow_still_closes():
    _write_artifact_dir(STAGING_ARTIFACTS / TID, TID)
    assert check_migration_complete(TID, "standard")[0] == "FAIL"

    STORED_ARTIFACTS.mkdir(parents=True)
    (STAGING_ARTIFACTS / TID).rename(STORED_ARTIFACTS / TID)

    assert check_migration_complete(TID, "standard")[0] == "PASS"


@pytest.mark.parametrize("root", ROOTS, ids=["staging", "stored"])
def test_docs_coverage_reads_the_investigation_where_it_lives(root):
    _write_artifact_dir(root / TID, TID)
    investigation = root / TID / "investigation.md"
    investigation.write_text(
        investigation.read_text(encoding="utf-8") + "\n## Docs Requiring Update\n- `docs/x.md` — changed\n",
        encoding="utf-8",
    )

    status, evidence = check_docs_to_update_coverage(TID, "standard")

    assert status == "FAIL"
    assert "docs/x.md" in evidence


@pytest.mark.parametrize("root", ROOTS, ids=["staging", "stored"])
def test_the_plan_gate_reads_the_plan_where_it_lives(root, capsys):
    (root / TID).mkdir(parents=True)
    (root / TID / "plan.md").write_text("# plan\n\n## Unresolved Questions\n- one\n", encoding="utf-8")

    gate_cli.site_plan_unresolved(argparse.Namespace(ticket_id=TID))

    assert capsys.readouterr().out.strip() == "UNRESOLVED_CHECK_JSON:true"


def _close_on_main(marker) -> None:
    _write_artifact_dir(STORED_ARTIFACTS / TID, TID)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("closed\n", encoding="utf-8")
    _publish_main()


@pytest.mark.parametrize("marker", [CLOSED_DONE, CLOSED_IN_FOLDER, CLOSURE_RECORD], ids=["done", "folder", "record"])
def test_a_reopened_ticket_with_the_old_files_fails(marker):
    _close_on_main(marker)

    status, evidence = check_staging_artifacts_complete(TID, "standard")

    assert status == "FAIL"
    assert "earlier closure" in evidence


@pytest.mark.parametrize("committed", [False, True], ids=["uncommitted", "committed"])
def test_a_reopened_ticket_with_a_changed_plan_passes(committed):
    _close_on_main(CLOSED_DONE)
    plan = STORED_ARTIFACTS / TID / "plan.md"
    plan.write_text(plan.read_text(encoding="utf-8") + "\nSecond pass.\n", encoding="utf-8")
    if committed:
        _git("commit", "-q", "-am", "reopen")

    assert check_staging_artifacts_complete(TID, "standard")[0] == "PASS"


def test_a_never_closed_ticket_with_artifacts_already_on_main_passes():
    _write_artifact_dir(STORED_ARTIFACTS / TID, TID)
    _publish_main()

    assert check_staging_artifacts_complete(TID, "standard")[0] == "PASS"


def test_when_git_cannot_answer_the_stored_files_do_not_pass():
    _write_artifact_dir(STORED_ARTIFACTS / TID, TID)
    _git("update-ref", "-d", "refs/remotes/origin/main")

    status, evidence = check_staging_artifacts_complete(TID, "standard")

    assert status == "FAIL"
    assert "git failed" in evidence


def test_the_readers_see_an_open_tickets_stored_artifacts():
    _write_artifact_dir(STORED_ARTIFACTS / TID, TID)
    investigation = STORED_ARTIFACTS / TID / "investigation.md"
    investigation.write_text("# i\n\n## Root cause\nThe draft cause.\n", encoding="utf-8")
    repo = Path.cwd()

    entry = next(e for e in collect_tickets(repo) if e["ticket_id"] == TID)
    assert str(investigation) in entry["artifact_files"]

    indexed = [d for d in _collect_corpus(repo) if d["source_type"] == "investigation"]
    assert [d["id"] for d in indexed] == [TID]

    text, source = _investigation_root_cause({"ticket_id": TID}, {"tickets_root": repo / TICKETS})
    assert text == "The draft cause." and str(investigation) in source
