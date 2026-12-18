"""Path allowlist for the no-code CI skip (TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS)."""

import io
import sys

import pytest

from tools.test_architecture.ci_no_code_skip import classify, main


@pytest.mark.parametrize("paths", [
    ["docs/guides/delivery_process.md"],
    ["docs/testing/x.md", "agent-working/tickets/inprogress/T.md"],
    [".claude/handover/x.md", "registries/tag_registry.jsonl", "registries/layer_registry.jsonl", "README.md"],
])
def test_no_code_paths_skip_code_lanes(paths):
    assert classify(paths) is False


@pytest.mark.parametrize("paths", [
    ["docs/mechanics/01_entity_anatomy.md"], ["docs/engine/kernel.md"], ["docs/parity_ledger/x.yaml"],
    ["docs/world_rules/x.md"], ["CLAUDE.md"], ["src/a.py"], ["tools/x.py"], ["tests/x.py"], ["data/a.json"],
    ["config/a.yaml"], ["content/a"], ["frontend/a.ts"], ["codebase/a"], ["Makefile"], ["pyproject.toml"],
    ["uv.lock"], [".github/workflows/test.yml"], ["registries/other.jsonl"],
    ["docs/guides/a.md", "src/a.py"],
])
def test_any_code_path_runs_code_lanes(paths):
    assert classify(paths) is True


def test_empty_diff_fails_open():
    assert classify([]) is True


def test_cli_prints_flag_and_fails_open_on_error(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("docs/guides/a.md\n"))
    assert main([]) == 0
    assert capsys.readouterr().out.strip() == "run_code_lanes=false"

    class Boom:
        def read(self):
            raise OSError("nope")

    monkeypatch.setattr(sys, "stdin", Boom())
    assert main([]) == 0
    assert capsys.readouterr().out.strip() == "run_code_lanes=true"
