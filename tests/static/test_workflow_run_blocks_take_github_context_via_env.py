"""Static guard for TCK-20261019-TEST-WORKFLOWS-GITHUB-CONTEXT-VIA-ENV-NOT-RUN.

A `${{ github.* }}`, `inputs.*`, `matrix.*`, `needs.*` or `steps.*` expression inside a `run:` block is substituted into the shell script text before the
shell sees it, so a value an attacker controls (a head_ref, a title, an output an earlier step derived from one) becomes code. Testing's workflows pass such values to the script through the step's `env:` and use `"${VAR}"` in the
script. Expressions in `name:`, `if:`, `concurrency:`, `with:` and `env:` are not shell and stay. This reads the YAML, so a multi-line `run:` is covered.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

_ROOT = Path(__file__).resolve().parent.parent.parent
_WORKFLOWS = _ROOT / ".github" / "workflows"
FILES = sorted([_WORKFLOWS / "test.yml", *_WORKFLOWS.glob("slow-regression*.yml"), _WORKFLOWS / "rpg-gate-report.yml", _WORKFLOWS / "paired-arms.yml", _WORKFLOWS / "rpg-stage.yml"])
CONTEXT = re.compile(r"\$\{\{\s*(?:github|inputs|matrix|needs|steps)\.")


def offending_steps(workflow_text: str) -> list[tuple[str, str]]:
    """``(job, step name)`` of each step whose ``run:`` interpolates a guarded context."""
    jobs = (yaml.safe_load(workflow_text) or {}).get("jobs", {})
    return [(job, step.get("name") or step.get("id") or "?") for job, body in jobs.items() for step in body.get("steps", []) if CONTEXT.search(str(step.get("run", "")))]


def test_the_guarded_workflow_files_exist() -> None:
    """Every guarded workflow is in the list, so a rename cannot drop one silently."""
    assert {p.name for p in FILES} >= {"test.yml", "slow-regression.yml", "slow-regression-watchdog.yml", "rpg-gate-report.yml", "paired-arms.yml", "rpg-stage.yml"}


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_no_run_block_interpolates_a_guarded_context(path: Path) -> None:
    """No `run:` block of a guarded workflow holds a guarded context expression."""
    assert offending_steps(path.read_text(encoding="utf-8")) == [], f"{path.name}: pass the value through the step's env: and use \"${{VAR}}\" in the script"


def test_the_guard_flags_an_interpolated_run_block_and_accepts_the_env_form() -> None:
    """The check itself: interpolated `run:` is flagged, the `env:` form is not."""
    bad = "jobs:\n  j:\n    steps:\n      - name: fetch\n        run: |\n          git fetch origin \"${{ github.head_ref }}\"\n"
    assert offending_steps(bad) == [("j", "fetch")]
    inputs = "jobs:\n  j:\n    steps:\n      - name: x\n        run: echo ${{ inputs.ref }}\n"
    assert offending_steps(inputs) == [("j", "x")]
    good = "jobs:\n  j:\n    steps:\n      - name: fetch\n        if: github.event_name == 'pull_request'\n        env:\n          HEAD_REF: ${{ github.head_ref }}\n        run: |\n          git fetch origin \"${HEAD_REF}\"\n"
    assert offending_steps(good) == []


@pytest.mark.parametrize("expression", ["matrix.world", "needs.plan.outputs.slug", "steps.started.outputs.t"])
def test_the_guard_flags_matrix_needs_and_steps_and_accepts_the_env_form(expression: str) -> None:
    """Each widened context is flagged in `run:` and accepted through `env:`."""
    bad = f"jobs:\n  j:\n    steps:\n      - name: x\n        run: echo ${{{{ {expression} }}}}\n"
    assert offending_steps(bad) == [("j", "x")]
    good = f"jobs:\n  j:\n    steps:\n      - name: x\n        env:\n          VALUE: ${{{{ {expression} }}}}\n        run: echo \"${{VALUE}}\"\n"
    assert offending_steps(good) == []
