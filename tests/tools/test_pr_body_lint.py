"""Tests for tools/delivery/pr_body_lint.py and its wiring (TCK-20261006-PR-BODY-ATTRIBUTION-TRAILER-NOT-CHECKED)."""
import json
from pathlib import Path

import pytest
import yaml

from tools.delivery import pr_body_lint, pr_render
from tools.delivery.pr_status import CommandResult
from tests.tools.test_delivery_pr_render import (
    FakeRunner, _git_diff_rule, _git_log_rule, _rendered_and_hand_filled_live,
)

_ROOT = Path(__file__).resolve().parents[2]
_GENERATED = "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)"
_SESSION = "https://claude.ai/code/session_01R6qK28EjtCtUQmohUDgC2a"


_SIMQ_BODY = "## Tickets\n| t |\n\n## SimQ coverage\n{text}\n\n## Review notes\nok\n\nCloses: TCK-1\n"


_SRC = ["src/core/x.py", "tests/tools/t.py"]
_NO_SRC = ["docs/a.md", "tools/delivery/pr_render.py"]


def test_simq_coverage_on_a_src_pr_fails_when_absent_empty_or_unfilled_and_passes_with_text():
    unfilled = _SIMQ_BODY.format(text=pr_render.SIMQ_PLACEHOLDER)
    assert pr_body_lint.find_missing_simq_coverage(unfilled, _SRC)
    assert pr_body_lint.find_missing_simq_coverage(_SIMQ_BODY.format(text=""), _SRC)
    assert pr_body_lint.find_missing_simq_coverage("## Tickets\n| t |\n\n## Review notes\nok\n", _SRC)  # section absent
    stale = pr_body_lint.find_missing_simq_coverage(_SIMQ_BODY.format(text=pr_render.NO_SRC_SIMQ_NA), _SRC)
    assert stale and "re-render" not in stale and "rendered before" in stale  # n/a from a pre-src render fails on a src/ PR
    assert pr_body_lint.find_missing_simq_coverage(_SIMQ_BODY.format(text="<!-- c -->" + pr_render.NO_SRC_SIMQ_NA), _SRC)
    assert pr_body_lint.NO_SRC_SIMQ_NA == pr_render.NO_SRC_SIMQ_NA
    for text in ("No new logic: a rename.", "Records BED_REFUSED; SimQ still cannot see who gave up, worth measuring."):
        assert pr_body_lint.find_missing_simq_coverage(_SIMQ_BODY.format(text=text), _SRC) is None


@pytest.mark.parametrize("text,files,warned", [
    ("None, on purpose, because it is small", _SRC, True), ("**None**, on purpose.", _SRC, True), ("None on purpose", _SRC, True),
    ("No new logic: a rename.", _SRC, False), ("none, on purpose", _NO_SRC, False), ("<!-- none, on purpose --> No new logic", _SRC, False)])
def test_the_ruled_out_simq_answer_is_warned_about_and_does_not_fail(tmp_path, capsys, text, files, warned):
    listed = tmp_path / "files.txt"
    listed.write_text("\n".join(files), encoding="utf-8")
    assert pr_body_lint.main(environ={"PR_BODY": _SIMQ_BODY.format(text=text), "PR_FILES_FILE": str(listed)}) == 0
    assert ("no longer an answer" in capsys.readouterr().out) is warned


def test_simq_coverage_on_a_non_src_pr_passes_whatever_the_section_says():
    for text in ("", pr_render.SIMQ_PLACEHOLDER, "n/a: no src/ change"):
        assert pr_body_lint.find_missing_simq_coverage(_SIMQ_BODY.format(text=text), _NO_SRC) is None
    assert pr_body_lint.find_missing_simq_coverage("## Tickets\n| t |\n", _NO_SRC) is None


def test_simq_coverage_is_not_judged_without_a_file_list_or_a_tickets_heading():
    assert pr_body_lint.find_missing_simq_coverage(_SIMQ_BODY.format(text=""), None) is None
    assert pr_body_lint.find_missing_simq_coverage("## SimQ coverage\n\n", _SRC) is None
    assert pr_body_lint.find_missing_simq_coverage(None, _SRC) is None


def test_main_fails_a_src_pr_with_an_unfilled_section_and_warns_and_passes_on_an_unreadable_file_list(tmp_path, capsys):
    unfilled = _SIMQ_BODY.format(text=pr_render.SIMQ_PLACEHOLDER)
    files = tmp_path / "files.txt"
    files.write_text("src/core/x.py\ndocs/a.md\n", encoding="utf-8")
    assert pr_body_lint.main(environ={"PR_BODY": unfilled, "PR_FILES_FILE": str(files)}) == 1
    assert "::error::" in capsys.readouterr().out
    files.write_text("docs/a.md\n", encoding="utf-8")
    assert pr_body_lint.main(environ={"PR_BODY": unfilled, "PR_FILES_FILE": str(files)}) == 0
    assert pr_body_lint.main(environ={"PR_BODY": unfilled, "PR_FILES_FILE": str(tmp_path / "absent.txt")}) == 0
    assert pr_body_lint.main(environ={"PR_BODY": unfilled}) == 0
    assert "::warning::SimQ coverage check skipped" in capsys.readouterr().out


def test_workflow_passes_the_changed_files_and_keeps_the_body_out_of_shell_text():
    workflow = yaml.safe_load((_ROOT / ".github/workflows/pr-body-lint.yml").read_text(encoding="utf-8"))
    assert workflow["permissions"]["pull-requests"] == "read"
    lint = next(s for s in workflow["jobs"]["pr-body-lint"]["steps"] if "pr_body_lint.py" in s.get("run", ""))
    assert "pulls/$PR_NUMBER/files" in lint["run"] and "PR_FILES_FILE" in lint["run"] and "${{" not in lint["run"]


def test_a_watch_line_in_the_review_notes_is_optional_for_the_lint(tmp_path, capsys):
    files = tmp_path / "files.txt"
    files.write_text("src/core/x.py\n", encoding="utf-8")
    watch = "Watch: traders restock within a day. Wrong if: no trade all run [count=trade; wrong=starved]"
    plain = _SIMQ_BODY.format(text="SimQ pillar economy")
    with_line = plain.replace("## Review notes\nok\n", f"## Review notes\nok\n{watch}\n")
    assert watch in with_line
    for body in (plain, with_line):
        assert pr_body_lint.main(environ={"PR_BODY": body, "PR_FILES_FILE": str(files)}) == 0
    assert "::error::" not in capsys.readouterr().out


def test_generated_with_line_is_found():
    assert pr_body_lint.find_attribution(f"## Review notes\nok\n\n{_GENERATED}\n") == [_GENERATED]


def test_session_link_only_is_found():
    assert pr_body_lint.find_attribution(f"body\n\n{_SESSION}") == [_SESSION]


def test_co_authored_by_line_is_found_case_insensitively():
    assert pr_body_lint.find_attribution("x\nco-authored-by: A <a@b.c>") == ["co-authored-by: A <a@b.c>"]


def test_clean_body_is_clean_and_prose_about_the_rule_is_not_a_hit():
    assert pr_body_lint.find_attribution("Clean.\nCloses: TCK-1") == []
    assert pr_body_lint.find_attribution("The rule: no Generated with line, no session link, no Co-Authored-By.") == []
    assert pr_body_lint.find_attribution(None) == []


def test_prose_that_quotes_the_trailer_mid_sentence_is_not_a_hit():
    """This ticket's own Request Summary reaches the PR body through `## What landed`."""
    quoted = (
        'no "\U0001F916 Generated with [Claude Code](...)" line, no\n'
        "`https://claude.ai/code/session_...` link, and no `Co-Authored-By`. It still happens. #369 merged with the\n"
        'the "Generated with" line, and #372 carries both lines.'
    )
    assert pr_body_lint.find_attribution(quoted) == []


def test_main_exit_codes_and_message(capsys):
    assert pr_body_lint.main(environ={"PR_BODY": "clean"}) == 0
    assert pr_body_lint.main(environ={"PR_BODY": f"x\n{_GENERATED}"}) == 1
    assert "attribution trailer in PR body" in capsys.readouterr().out
    assert pr_body_lint.main(environ={}) == 0


def _check(tmp_path, trailer):
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)
    if trailer:
        live_body += "\n\n" + trailer
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": live_body}), "")),
        *rules,
    ])
    return pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)


def test_check_reports_a_generated_with_trailer_and_fails_the_match(tmp_path):
    result = _check(tmp_path, _GENERATED)
    assert result["matches"] is False
    assert result["attribution_found"] == [_GENERATED]
    assert result["differing_sections"] == []


def test_check_reports_a_session_link_only_trailer(tmp_path):
    result = _check(tmp_path, _SESSION)
    assert result["matches"] is False and result["attribution_found"] == [_SESSION]


def test_check_on_a_clean_body_is_unchanged(tmp_path):
    result = _check(tmp_path, None)
    assert result["matches"] is True and result["attribution_found"] == []


def test_workflow_runs_the_lint_on_the_pr_body_events():
    workflow = yaml.safe_load((_ROOT / ".github/workflows/pr-body-lint.yml").read_text(encoding="utf-8"))
    triggers = workflow.get("on") or workflow.get(True)
    assert triggers["pull_request"]["types"] == ["opened", "edited", "synchronize"]
    steps = workflow["jobs"]["pr-body-lint"]["steps"]
    lint = next(step for step in steps if "pr_body_lint.py" in step.get("run", ""))
    assert lint["env"]["PR_BODY"] == "${{ github.event.pull_request.body }}"
    assert "${{" not in lint["run"]  # the body reaches the script through env, never shell text


# --- TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE: the lifecycle line follows the template -----------------------

_NEW_BODY = ("## Behaviour change\n{line}\n## Verification\n- Result: ok\n\n## Tickets\n| TCK-20261201-NEW | standard | t |\n")


def test_the_lifecycle_line_passes_in_behaviour_change_and_in_verification_during_the_cut_over():
    line = f"{pr_body_lint.LIFECYCLE_LINE} N/A: no src change\n"
    assert pr_body_lint.find_missing_lifecycle(_NEW_BODY.format(line=line)) is None
    old_layout = "## Verification\n- Tests: ok\n" + line + "\n## Tickets\n| TCK-20261201-NEW | standard | t |\n"
    assert pr_body_lint.find_missing_lifecycle(old_layout) is None


def test_a_missing_lifecycle_line_is_advisory_and_exits_zero(capsys):
    body = _NEW_BODY.format(line="- src: no\n")
    assert pr_body_lint.find_missing_lifecycle(body) is not None
    assert pr_body_lint.main(environ={"PR_BODY": body}) == 0
    assert "advisory" in capsys.readouterr().out


def test_lifecycle_heading_comes_from_the_template_and_falls_back_when_it_is_missing(tmp_path):
    assert pr_body_lint.lifecycle_heading() == "## Behaviour change"
    renamed = tmp_path / "t.md"
    renamed.write_text("## Summary\n{{summary}}\n\n## What changes\n{{behaviour_change|lines=3}}\n", encoding="utf-8")
    assert pr_body_lint.lifecycle_heading(str(renamed)) == "## What changes"
    assert pr_body_lint.lifecycle_heading(str(tmp_path / "absent.md")) == "## Behaviour change"


def test_the_workflow_sparse_checkout_lists_the_lint_and_the_template():
    workflow = yaml.safe_load((_ROOT / ".github/workflows/pr-body-lint.yml").read_text(encoding="utf-8"))
    checkout = next(s for s in workflow["jobs"]["pr-body-lint"]["steps"] if "checkout" in s.get("uses", ""))
    assert checkout["with"]["sparse-checkout"].split() == ["tools/delivery/pr_body_lint.py", "tools/delivery/templates/pr_body.md"]
