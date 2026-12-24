"""TCK-20261006-TOOLS-SHARDS-MISSING-FROM-WORKTREES: the settings.json hook commands under tools/agent-monitoring/ resolve the
repo top level, so a session whose cwd is a subdirectory still writes its tools.jsonl row (before, `python3 tools/...` from a
subdirectory found no script and `|| true` hid it).

Runs the real settings.json command in a throwaway clone of this repo, with its own git directory, so neither the real data
tree nor the real host store is written (a `git worktree` shares the git common dir, where the store lives)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(REPO_ROOT / "tools" / "agent-monitoring"))

import monitoring_store  # noqa: E402

SETTINGS = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text())["hooks"]
PAYLOAD = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {}, "session_id": "subdir-probe"})


def _command(event: str, script: str) -> str:
    found = [h["command"] for g in SETTINGS[event] for h in g["hooks"] if script in h["command"]]
    assert len(found) == 1, (event, script, found)
    return found[0]


@pytest.mark.parametrize("event,script", [
    ("PreToolUse", "pre_tool_hook.py"), ("PreToolUse", "cd_prefix_advisory_hook.py"), ("PostToolUse", "post_tool_hook.py"),
    ("PostToolUse", "retro_nudge_hook.py"), ("PostToolUse", "epic_staleness_check.py"),
])
def test_agent_monitoring_hook_commands_resolve_the_repo_top_level(event, script):
    command = _command(event, script)
    assert command.startswith("R=$(git rev-parse --show-toplevel") and f'test -f "$R/tools/agent-monitoring/{script}"' in command
    assert f'cd "$R" && python3 tools/agent-monitoring/{script}' in command
    assert command.endswith("|| true")


@pytest.fixture
def checkout(tmp_path):
    clone = tmp_path / "clone"
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(REPO_ROOT), str(clone)], check=True)
    subprocess.run(["git", "checkout", "-q", "--detach", head], cwd=clone, check=True)
    return clone


def _tools_shards(wt: Path) -> set[Path]:
    return set((wt / AGENT_MONITORING / "data").glob("*/*tools.jsonl"))


def _probe_rows(data_dir: Path) -> int:
    # counts this test's own rows only: other sessions' hooks may write to the real store while it runs
    return sum("subdir-probe" in line for p in data_dir.glob("*/*tools.jsonl") for line in p.read_text(encoding="utf-8").splitlines())


@pytest.mark.parametrize("subdir", ["", "docs", "tools/agent-monitoring"])
def test_post_tool_hook_command_writes_a_row_from_a_subdirectory(checkout, subdir, monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    real_stores = [monitoring_store.store_data_dir(REPO_ROOT), monitoring_store.only_dir(REPO_ROOT)]
    real_before = [_probe_rows(d) for d in real_stores]
    before = _tools_shards(checkout)
    result = subprocess.run(["bash", "-c", _command("PostToolUse", "post_tool_hook.py")], cwd=checkout / subdir,
                            input=PAYLOAD, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0
    new = _tools_shards(checkout) - before
    assert not new  # `store` mode: the clone's work tree gets no row
    assert not (checkout / subdir / "agent-working").exists() or subdir == ""  # nothing stray under the subdirectory
    assert not (checkout / subdir / ".claude").exists() or subdir == ""
    assert _probe_rows(monitoring_store.only_dir(checkout))  # the clone's own store
    assert [_probe_rows(d) for d in real_stores] == real_before
