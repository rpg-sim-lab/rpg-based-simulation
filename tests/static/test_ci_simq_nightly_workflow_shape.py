"""Shape of .github/workflows/simq-nightly.yml (TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE)."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / ".github/workflows/simq-nightly.yml").read_text(encoding="utf-8")
WF = yaml.safe_load(TEXT)
TRIGGERS = WF.get("on", WF.get(True))
TEST_YML = (ROOT / ".github/workflows/test.yml").read_text(encoding="utf-8")


def steps(job):
    return WF["jobs"][job]["steps"]


def test_only_schedule_and_dispatch_trigger_it():
    assert set(TRIGGERS) == {"schedule", "workflow_dispatch"}


def test_concurrency_never_cancels_and_is_per_event():
    group = WF["concurrency"]
    assert group["cancel-in-progress"] is False and "github.event_name" in group["group"]


def test_no_expression_reaches_a_run_body():
    for name, job in WF["jobs"].items():
        for step in job["steps"]:
            assert "${{" not in step.get("run", ""), f"{name}: {step.get('name')}: values reach `run:` through env: only"


def test_every_action_is_pinned_by_sha_and_every_job_has_a_timeout():
    for use in re.findall(r"uses:\s*(\S+)", TEXT):
        assert re.search(r"@[0-9a-f]{40}$", use), use
    assert all("timeout-minutes" in job for job in WF["jobs"].values())


def test_baseline_rows_upload_is_scheduled_only_and_runs_before_the_verdict():
    names = [s.get("name") or s.get("uses") for s in steps("aggregate")]
    upload = next(s for s in steps("aggregate") if s.get("with", {}).get("name") == "simq-nightly-rows")
    assert "github.event_name == 'schedule'" in upload["if"] and "always()" in upload["if"]
    assert steps("aggregate").index(upload) < names.index("Verdict")
    assert sum(1 for s in TEXT.splitlines() if "name: simq-nightly-rows" in s) == 1  # no dispatch or confirm path can write the baseline name


def test_confirm_has_its_own_artifact_name():
    upload = next(s for s in steps("confirm") if "upload-artifact" in s.get("uses", ""))
    assert upload["with"]["name"].startswith("simq-confirm-")


def test_issue_post_is_scheduled_main_only_and_other_events_write_no_issue():
    post = next(s for s in steps("aggregate") if s.get("name") == "Update the rolling issue")
    assert "github.event_name == 'schedule'" in post["if"] and "refs/heads/main" in post["if"]
    assert WF["jobs"]["aggregate"]["permissions"]["issues"] == "write"
    assert all("issues" not in job.get("permissions", {}) for n, job in WF["jobs"].items() if n != "aggregate")


def test_aggregate_runs_after_a_failed_shard_and_every_shard_tests_the_planned_sha():
    assert "!cancelled()" in WF["jobs"]["aggregate"]["if"]
    for job in ("shard", "aggregate"):
        checkout = steps(job)[0]
        assert checkout["with"]["ref"] == "${{ needs.plan.outputs.sha }}"


def test_old_informational_job_is_gone_from_test_yml():
    assert "simq-grade-drift" not in yaml.safe_load(TEST_YML)["jobs"]
    assert "simq-full-audit" not in TEST_YML


def test_confirm_runs_a_copy_of_the_dispatch_refs_script_not_the_checked_out_sha():
    run = next(s for s in steps("confirm") if s.get("name") == "Rerun the keys on both shas")["run"]
    assert run.index('cp tools/rpg_measure/simq_nightly.py "${RUNNER_TEMP}/simq_nightly.py"') < run.index("git checkout --detach")
    assert 'PYTHONPATH=. python "${RUNNER_TEMP}/simq_nightly.py" confirm' in run
    assert "python tools/rpg_measure/simq_nightly.py" not in run and "PYTHONPATH=. python \"${RUNNER_TEMP}/simq_nightly.py\" confirm-report" in run


def test_a_failed_baseline_lookup_uploads_no_baseline_rows():
    upload = next(s for s in steps("aggregate") if s.get("with", {}).get("name") == "simq-nightly-rows")
    assert "steps.baseline.outputs.failed != 'true'" in upload["if"]
    dispatch_style = next(s for s in steps("aggregate") if str(s.get("with", {}).get("name", "")).startswith("simq-dispatch-rows"))
    assert "steps.baseline.outputs.failed == 'true'" in dispatch_style["if"]


def test_confirm_validates_its_inputs_and_plan_runs_in_the_locked_env():
    run = next(s for s in steps("confirm") if s.get("name") == "Rerun the keys on both shas")["run"]
    assert "set -f" in run and "40-hex" in run and "not a run key" in run
    assert any("uv sync" in str(s.get("run", "")) for s in steps("plan"))
