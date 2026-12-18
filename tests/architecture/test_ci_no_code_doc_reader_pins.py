"""Guard for the no-code CI skip (TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS).

A test file in a lane that skips on no-code PRs and reads a docs/, agent-working/ or .claude/ path at
runtime must be pinned in tools/test_architecture/ci_doc_reader_pins.txt, which unit-infra runs on
no-code and draft PRs. The detector is the one the pin list was generated from.
"""

import functools
from pathlib import Path

import yaml

from tools.test_architecture import ci_no_code_skip as m

_REPO = Path(__file__).resolve().parents[2]
_WORKFLOW = _REPO / ".github" / "workflows" / "test.yml"


@functools.lru_cache(maxsize=1)
def _detected():
    """One scan per session (it parses every test file in the skippable lanes)."""
    roots = m.skippable_test_roots(_WORKFLOW.read_text(encoding="utf-8"))
    return tuple(m.doc_readers_in(_REPO, roots)), tuple(roots)


def _unpinned(repo: Path, roots, pins):
    return [f for f in m.doc_readers_in(repo, roots) if f not in set(pins)]


def test_pin_list_is_not_empty():
    # The workflow step fails on an empty list (pytest with no paths would run the default tree).
    assert m.read_pins()
    assert "names no test file" in _WORKFLOW.read_text(encoding="utf-8")


def test_every_doc_reader_in_a_skippable_lane_is_pinned():
    missing = [f for f in _detected()[0] if f not in set(m.read_pins())]
    assert not missing, (
        "These tests read a no-code-allowlisted path but sit in a lane that skips on no-code PRs. "
        "Regenerate the pins: python3 -m tools.test_architecture.ci_no_code_skip --pins\n" + "\n".join(missing)
    )


def test_pin_list_names_no_stale_file():
    stale = [p for p in m.read_pins() if p not in set(_detected()[0])]
    assert not stale, f"pinned but no longer detected (or deleted): {stale}"


def test_guard_goes_red_for_an_unpinned_doc_reader(tmp_path):
    lane = tmp_path / "tests" / "unit" / "fake"
    lane.mkdir(parents=True)
    (lane / "test_reads_docs.py").write_text(
        "from pathlib import Path\n\ndef test_x():\n    Path('docs/guides/x.md').read_text()\n",
        encoding="utf-8",
    )
    (lane / "test_data_ref.py").write_text(
        "def test_y():\n    assert 'see docs/guides/x.md' == 'see docs/guides/x.md'\n", encoding="utf-8"
    )
    assert _unpinned(tmp_path, ["tests/unit/fake"], []) == ["tests/unit/fake/test_reads_docs.py"]
    assert _unpinned(tmp_path, ["tests/unit/fake"], ["tests/unit/fake/test_reads_docs.py"]) == []


def test_kept_doc_dirs_are_not_doc_readers(tmp_path):
    f = tmp_path / "test_bible.py"
    f.write_text("from pathlib import Path\n\ndef test_x():\n    Path('docs/mechanics/01.md').read_text()\n")
    assert m.find_doc_readers(f) is False


def test_the_guard_itself_and_kept_dirs_are_outside_the_skippable_lanes():
    roots = _detected()[1]
    for kept in ("tests/architecture", "tests/unit/docs", "tests/unit/tools", "tests/tools"):
        assert not any(r == kept or r.startswith(kept + "/") for r in roots), kept


def test_workflow_wires_the_gate_into_every_heavy_lane():
    jobs = yaml.safe_load(_WORKFLOW.read_text(encoding="utf-8"))["jobs"]
    for job in m.SKIPPABLE_JOBS:
        assert "run_code_lanes" in jobs[job]["if"] or job == "unit-infra", job
        assert "changed-files" in jobs[job]["needs"], job
    # unit-infra keeps docs and tools steps unconditionally
    steps = {s.get("name"): s for s in jobs["unit-infra"]["steps"]}
    assert "run_code_lanes" not in steps["Run: tests/unit/docs"]["if"]
    assert "run_code_lanes" not in steps["Run: tests/unit/tools"]["if"]
    assert "run_code_lanes" in steps["Run: tests/unit/domains"]["if"]
    # agent orchestration runs on no-code and draft PRs
    assert "run_code_lanes" not in jobs["agent-orchestration"]["if"]


def test_pull_request_types_include_ready_for_review():
    on = yaml.safe_load(_WORKFLOW.read_text(encoding="utf-8"))[True]
    assert "ready_for_review" in on["pull_request"]["types"]
