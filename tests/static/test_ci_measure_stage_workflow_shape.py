"""Static guard for TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS: the stage workflow runs only by hand, with a read-only token.

The actions' SHA pins and the env-passed context are checked for it by test_workflow_actions_pinned_by_sha.py and
test_workflow_run_blocks_take_github_context_via_env.py.
"""
from pathlib import Path

import yaml

_PATH = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "rpg-stage.yml"
_DOC = yaml.safe_load(_PATH.read_text(encoding="utf-8"))


def test_the_only_trigger_is_a_manual_dispatch() -> None:
    """Nothing starts a stage but a person."""
    assert list(_DOC[True]) == ["workflow_dispatch"]  # PyYAML reads the key `on` as True


def test_the_token_only_reads_and_no_checkout_keeps_it() -> None:
    """The workflow runs code from a sha input, so the token stays read-only and out of the checkout."""
    assert _DOC["permissions"] == {"contents": "read"}
    assert [name for name, job in _DOC["jobs"].items() if "permissions" in job] == []
    checkouts = [s for job in _DOC["jobs"].values() for s in job["steps"] if str(s.get("uses", "")).startswith("actions/checkout@")]
    assert checkouts and all(s["with"]["persist-credentials"] is False for s in checkouts)


def test_one_failed_cell_does_not_cancel_the_others_and_the_table_checks_every_cell_first() -> None:
    """A partial stage is refused before the table can leave a cell out."""
    assert _DOC["jobs"]["cell"]["strategy"]["fail-fast"] is False
    step = next(s for s in _DOC["jobs"]["table"]["steps"] if s.get("name") == "Check every planned cell, then run the table")
    assert step["run"].index("stage_plan.py\" verify") < step["run"].index("day_night_table_v5.py")
