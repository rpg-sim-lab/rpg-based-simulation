"""The Viewer workflow: runs the Godot tests when the viewer changes, with a checked engine and pinned actions."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
TEXT = (REPO / ".github/workflows/viewer.yml").read_text(encoding="utf-8")
WORKFLOW = yaml.safe_load(TEXT)
TRIGGERS = WORKFLOW[True]  # YAML 1.1 reads the key `on` as true
STEPS = [step for job in WORKFLOW["jobs"].values() for step in job["steps"]]


def test_it_runs_when_the_viewer_or_its_fixtures_change():
    for event in ("pull_request", "push"):
        assert {"viewer/**", "tests/fixtures/review_record/**", ".github/workflows/viewer.yml"} <= set(TRIGGERS[event]["paths"])
    assert "workflow_dispatch" in TRIGGERS


def test_the_engine_is_checked_before_it_is_unpacked():
    script = "\n".join(step.get("run", "") for step in STEPS)
    assert 0 <= script.find("sha512sum -c") < script.find("unzip")


def test_every_action_is_pinned_to_a_commit():
    used = [step["uses"] for step in STEPS if "uses" in step]
    assert used
    assert all(re.fullmatch(r"[^@]+@[0-9a-f]{40}", action) for action in used)
