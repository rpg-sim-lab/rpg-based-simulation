"""TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY: the tool-count snippet in simq-audit.js counts store rows."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(_REPO_ROOT / "tools" / "agent-monitoring"))

import monitoring_store as store  # noqa: E402

WEEK = "2026-W52"
RUN = "SIMQ-AUDIT-TEST"


def _snippet() -> str:
    source = (_REPO_ROOT / ".claude" / "workflows" / "simq-audit.js").read_text(encoding="utf-8")
    found = re.search(r'python3 -c "\n(.*?)\n"\n  Save the JSON dict result as TOOL_COUNTS', source, re.DOTALL)
    assert found, "simq-audit.js no longer holds the TOOL_COUNTS snippet in this form"
    return found.group(1).replace("${runIdLiteral}", RUN)


def _lines(*rows: tuple[str, int, int]) -> str:
    return "".join(json.dumps({"run_id": run, "seq": seq, "n": n}) + "\n" for run, seq, n in rows)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with a monitoring store and no exports."""
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    checkout = tmp_path / "main"
    checkout.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=checkout, check=True, capture_output=True)
    return checkout


def _counts(checkout: Path) -> dict:
    env = {**os.environ, "PYTHONPATH": str(_REPO_ROOT / "tools" / "agent-monitoring") + os.pathsep + str(_REPO_ROOT),
           "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-c", _snippet()], cwd=checkout, env=env, check=True,
                          capture_output=True, text=True)
    return json.loads(done.stdout)


def _only(checkout: Path) -> Path:
    return checkout / ".git" / store.STORE_DIRNAME / store.ONLY_DIRNAME / WEEK / "tools.jsonl"


def test_rows_that_are_only_in_the_store_are_counted_per_seq(clone: Path) -> None:
    """The run's rows are counted per seq; another run's rows are not."""
    _write(_only(clone), _lines((RUN, 2, 1), (RUN, 2, 2), (RUN, 3, 3), ("OTHER-RUN", 2, 4), ("OTHER-RUN", 9, 5)))
    assert _counts(clone) == {"2": 2, "3": 1}


def test_a_row_in_both_the_store_and_an_export_counts_once(clone: Path) -> None:
    """An exported row is not counted again from the store."""
    exported = _lines((RUN, 2, 1), (RUN, 3, 2))
    _write(_only(clone), exported + _lines((RUN, 3, 3)))
    name = f"b{store.EXPORT_MARK}{store.host_id(clone, create=True)}.tools.jsonl"
    _write(clone / AGENT_MONITORING / "data" / WEEK / name, exported)
    assert _counts(clone) == {"2": 1, "3": 2}
