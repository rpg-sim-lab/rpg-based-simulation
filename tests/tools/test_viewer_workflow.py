"""The Viewer workflow: the Godot tests, then the Windows build and one start of it, with checked downloads and pinned actions."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
TEXT = (REPO / ".github/workflows/viewer.yml").read_text(encoding="utf-8")
WORKFLOW = yaml.safe_load(TEXT)
TRIGGERS = WORKFLOW[True]  # YAML 1.1 reads the key `on` as true
STEPS = [step for job in WORKFLOW["jobs"].values() for step in job["steps"]]


def test_it_runs_when_the_viewer_or_its_fixtures_change() -> None:
    """A change of the viewer, its fixtures or the workflow starts it, and so does a hand."""
    for event in ("pull_request", "push"):
        assert {"viewer/**", "tests/fixtures/review_record/**", ".github/workflows/viewer.yml"} <= set(TRIGGERS[event]["paths"])
    assert "workflow_dispatch" in TRIGGERS


def test_every_download_is_checked_before_it_is_unpacked() -> None:
    """Each step that unpacks checks the sum first."""
    unpacking = [step["run"] for step in STEPS if "unzip" in step.get("run", "")]
    assert len(unpacking) == 3  # the engine twice, the export templates once
    assert all(0 <= script.find("sha512sum -c") < script.find("unzip") for script in unpacking)


def test_the_preset_packs_the_data_and_leaves_out_tests_add_on_and_tools() -> None:
    """One Windows x86_64 program with its data inside, the JSON files with it."""
    preset = (REPO / "viewer/export_presets.cfg").read_text(encoding="utf-8")
    assert 'name="Windows"' in preset
    assert 'include_filter="*.json"' in preset
    left_out = re.search(r'exclude_filter="([^"]*)"', preset)
    assert left_out is not None
    assert {"test/*", "addons/*", "tools/*", "art/export/*", "reports/*"} <= set(left_out[1].split(","))
    assert "binary_format/embed_pck=true" in preset
    assert 'binary_format/architecture="x86_64"' in preset


def test_the_build_follows_the_tests_and_the_windows_check_follows_the_build() -> None:
    """Nothing is built from a failing viewer, and what is built is started on Windows."""
    jobs = WORKFLOW["jobs"]
    assert jobs["build-windows"]["needs"] == "godot-tests"
    assert jobs["check-windows"]["needs"] == "build-windows"
    assert jobs["check-windows"]["runs-on"].startswith("windows")


def test_no_job_may_write_and_only_the_build_reads_other_runs() -> None:
    """Read rights only; other runs' uploads only for the example record."""
    assert WORKFLOW["permissions"] == {"contents": "read"}
    rights = {name: job["permissions"] for name, job in WORKFLOW["jobs"].items() if "permissions" in job}
    assert rights == {"build-windows": {"contents": "read", "actions": "read"}}


def test_nothing_of_a_pull_requests_text_reaches_a_shell() -> None:
    """No expression is pasted into a script."""
    assert not any("${{" in step.get("run", "") for step in STEPS)


def test_the_windows_check_looks_for_the_line_the_program_writes() -> None:
    """The workflow and `RecordCheck` agree on how the line starts."""
    written = (REPO / "viewer/start/record_check.gd").read_text(encoding="utf-8")
    assert '"check: ' in written
    assert any("-Pattern '^check: '" in step.get("run", "") for step in STEPS)


def test_every_action_is_pinned_to_a_commit() -> None:
    """A tag can be moved; a commit cannot."""
    used = [step["uses"] for step in STEPS if "uses" in step]
    assert used
    assert all(re.fullmatch(r"[^@]+@[0-9a-f]{40}", action) for action in used)
