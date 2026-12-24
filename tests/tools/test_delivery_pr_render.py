"""Tests for tools/delivery/pr_render.py (TCK-20260924-DELIVERY-PR-RENDERER).

One section per Acceptance Criterion, per agent-working/staging_artifacts/TCK-20260924-DELIVERY-PR-RENDERER/
test_plan.md. Fixture tickets are small throwaway .md files under tmp_path; git calls are faked.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

from tools.delivery import pr_render
from tools.delivery.pr_status import CommandResult
from tools.agent_working_paths import STORED_ARTIFACTS, TICKETS, posix


def _write_ticket(root: Path, ticket_id, layer, title, tier="standard",
                   request_summary="First paragraph of the summary.\n\nSecond paragraph.",
                   test_summary="pytest ran, 5 passed.", completion_summary="Done, no gaps."):
    path = root / f"{ticket_id}.md"
    path.write_text(f"""---
status: active
layer: {layer}
authority: P2
audience: agent
ticket_id: {ticket_id}
phase: open
date: 2026-09-24
tags: []
---

# {ticket_id}

## Title
{title}

## Status
DONE

## Tier
{tier}

## Type
feature

## Priority
P2

## Request Summary
{request_summary}

## Test Summary
{test_summary}

## Completion Summary
{completion_summary}
""", encoding="utf-8")
    return path


class FakeRunner:
    def __init__(self, rules):
        self.rules = rules
        self.calls = []

    def __call__(self, cmd, timeout=30):
        self.calls.append(cmd)
        for predicate, result in self.rules:
            if predicate(cmd):
                return result
        raise AssertionError(f"no rule matched {cmd!r}")


def _git_log_rule(subjects):
    return (
        lambda cmd: cmd[:2] == ["git", "log"],
        CommandResult(0, "\n".join(subjects) + "\n", ""),
    )


def _git_diff_rule(paths):
    return (
        lambda cmd: cmd[:2] == ["git", "diff"],
        CommandResult(0, "\n".join(paths) + "\n", ""),
    )


REAL_LAYER_REGISTRY = Path("registries/layer_registry.jsonl")


def _section(body, heading):
    """The text under one H2 heading, up to the next H2 (TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE)."""
    rest = body.split(heading + "\n", 1)[1]
    return re.split(r"^## ", rest, maxsplit=1, flags=re.MULTILINE)[0]


def _gap_lines(body):
    return [ln for ln in _section(body, "## Verification").splitlines() if ln.startswith("- Known gap:")]


# ---------------------------------------------------------------------------
# AC1 / AC2 — normal flow
# ---------------------------------------------------------------------------

def test_single_ticket_title_and_scope_in_registry(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-EXAMPLE-ONE", "ai", "Do the example thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-EXAMPLE-ONE: do the thing"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-EXAMPLE-ONE.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert result["title"] == "ai: Do the example thing (1 ticket)"
    assert "ai" in {json.loads(l)["layer"] for l in REAL_LAYER_REGISTRY.read_text().splitlines() if l.strip()}
    assert result["warnings"] == []


def test_unregistered_layer_reported_not_defaulted(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-EXAMPLE-TWO", "totally-not-a-real-layer", "Thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-EXAMPLE-TWO: do it"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-EXAMPLE-TWO.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert any("not in" in w and "totally-not-a-real-layer" in w for w in result["warnings"])


def test_two_tickets_title_and_table_rows(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "First thing")
    _write_ticket(tickets_root, "TCK-20260924-B", "ai", "Second thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-B: y"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md", "agent-working/tickets/TCK-20260924-B.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert "(2 tickets)" in result["title"]
    table_rows = [l for l in result["body"].splitlines() if l.startswith("| TCK-")]
    assert len(table_rows) == 2


# ---------------------------------------------------------------------------
# AC3 / AC4 / AC5 — body shape and attribution
# ---------------------------------------------------------------------------

def test_body_contains_all_spec_sections_in_order_and_closes(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    body = result["body"]
    headings = ["## Summary", "## Problem", "## Change", "## Behaviour change", "## Verification", "## Revert path", "## Tickets", "## Review notes"]
    positions = [body.index(h) for h in headings]
    assert positions == sorted(positions)
    assert "## What landed" not in body and "## Why" not in body
    assert "Closes: TCK-20260924-A" in body
    assert body.index("## Review notes") < body.index("Closes:")


def test_no_attribution_trailer_in_rendered_body(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    for marker in ("Co-Authored-By", "claude.ai/code", "Generated with"):
        assert marker not in result["body"]
        assert marker not in result["title"]


def test_review_notes_is_a_distinguishable_placeholder(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert pr_render._REVIEW_NOTES_PLACEHOLDER in result["body"]
    assert "UNFILLED" in pr_render._REVIEW_NOTES_PLACEHOLDER


# ---------------------------------------------------------------------------
# AC6 — known gaps
# ---------------------------------------------------------------------------

def test_known_gap_from_test_summary_renders_into_verification(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(
        tickets_root, "TCK-20260924-A", "ai", "Thing",
        test_summary="Result: 5 passed\n`data_runs_clean` FAIL — shared-worktree data, not this ticket's own output.",
    )
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert _gap_lines(result["body"]) == ["- Known gap: `data_runs_clean` FAIL — shared-worktree data, not this ticket's own output."]


def test_no_gap_states_none_stated(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert "none stated" in result["body"]
    assert pr_render.KNOWN_GAPS_NONE_STATED in result["body"]


def _render_with_summary(tmp_path, **sections):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing", **sections)
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    return pr_render.render(tickets_root=tickets_root, run_command=runner)["body"]


def test_known_gap_marker_surfaces_without_fail(tmp_path):
    body = _render_with_summary(tmp_path, completion_summary="Done.\n- Known gap: ntfy not re-proven this run.")
    assert _gap_lines(body) == ["- Known gap: ntfy not re-proven this run."]
    assert "none stated" not in body


def test_star_list_marker_is_stripped_in_the_rendered_gap(tmp_path):
    body = _render_with_summary(tmp_path, completion_summary="* Known gap: star item.")
    assert _gap_lines(body) == ["- Known gap: star item."]


def test_line_with_fail_and_known_gap_appears_once(tmp_path):
    body = _render_with_summary(tmp_path, test_summary="Known gap: x FAIL in lane y")
    assert _section(body, "## Verification").count("x FAIL in lane y") == 1  # shown once: the Result line is that line


def test_prose_mentioning_gap_does_not_surface(tmp_path):
    body = _render_with_summary(tmp_path, completion_summary="No gaps remain, except as stated in the record, and a known gap: lowercase.")
    assert pr_render.KNOWN_GAPS_NONE_STATED in body

# TCK-20261116-PR-RENDER-REVERT-EVIDENCE-READ-AS-KNOWN-GAP
def test_a_revert_evidence_line_with_fail_is_not_a_gap(tmp_path):
    summary = "- Revert evidence: with the fix reverted, 3 tests FAIL\n* Revert evidence: lone star item FAIL"
    assert pr_render.extract_known_gaps({"test_summary": summary}) == []
    body = _render_with_summary(tmp_path, test_summary=summary)
    assert _gap_lines(body) == [] and "none stated" in body  # the Tests line quotes the summary; only the Known gaps lines count


def test_a_real_fail_line_that_is_not_revert_evidence_still_lands_in_known_gaps(tmp_path):
    body = _render_with_summary(tmp_path, test_summary="- Revert evidence: with the fix reverted, 3 tests FAIL\n2 FAIL (pre-existing)")
    assert _gap_lines(body) == ["- Known gap: 2 FAIL (pre-existing)"]
    assert pr_render.extract_known_gaps({"test_summary": "- Revert evidence (lower: revert evidence FAIL)\nrevert evidence: 1 FAIL"}) == [
        "revert evidence: 1 FAIL"]  # only the exact, case-sensitive prefix is skipped


def test_a_known_gap_line_is_still_a_gap_next_to_revert_evidence(tmp_path):
    body = _render_with_summary(tmp_path, completion_summary="- Known gap: x not proven.\n- Revert evidence: 2 tests FAIL")
    assert _gap_lines(body) == ["- Known gap: x not proven."]


def test_a_ticket_whose_only_fail_line_is_revert_evidence_renders_known_gaps_none_stated(tmp_path):
    body = _render_with_summary(tmp_path, test_summary="12 passed.\n- Revert evidence: with X reverted, 3 tests FAIL")
    assert pr_render.KNOWN_GAPS_NONE_STATED in body



def test_no_ticket_path_uses_the_same_empty_wording(tmp_path):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    _write_ticket(tickets_root / "done", "TCK-20260924-A", "ai", "Already closed upstream")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: follow-up evidence"]),
        _git_diff_rule(["docs/world_rules/foundations/state-ownership.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner, theme="t", scope="ai", why="w")
    assert pr_render.NO_TICKET_NA in _section(result["body"], "## Verification")


# ---------------------------------------------------------------------------
# AC7 — discovery mismatch
# ---------------------------------------------------------------------------

def test_commit_and_changed_file_mismatch_is_reported(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-GHOST: y"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert any("mismatch" in w and "TCK-20260924-GHOST" in w for w in result["warnings"])
    assert any("TCK-20260924-GHOST" in w and "no ticket file found" in w for w in result["warnings"])


# ---------------------------------------------------------------------------
# AC8 — --check mode
# ---------------------------------------------------------------------------

def test_check_reports_no_difference_when_identical(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    rendered = pr_render.render(
        tickets_root=tickets_root,
        run_command=FakeRunner([
            _git_log_rule(["TCK-20260924-A: x"]),
            _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
        ]),
    )
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": rendered["body"]}), "")),
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is True


def test_check_reports_difference_when_changed(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": "totally different", "body": "totally different"}), "")),
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is False


def test_check_exits_zero_via_cli(tmp_path, monkeypatch):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": "different", "body": "different"}), "")),
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    monkeypatch.setattr(pr_render, "default_run_command", runner)
    monkeypatch.setattr(pr_render, "_DEFAULT_TICKETS_ROOT", tickets_root)
    exit_code = pr_render.main(["--check", "--json"])
    assert exit_code == 0


# ---------------------------------------------------------------------------
# AC9 — the template file drives the section list, not hardcoded literals
# ---------------------------------------------------------------------------

def test_rendered_output_follows_altered_template_fixture(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    template_path = tmp_path / "t.md"
    template_path.write_text("## Summary\n{{summary|lines=2}}\n\n## Review notes\n{{hand_filled}}\n\nCloses: {{closes}}\n")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, template_path=template_path, run_command=runner)
    assert "## Tickets" not in result["body"]
    assert "## Summary" in result["body"]


# ---------------------------------------------------------------------------
# AC10 — CLAUDE.md still points at the guide
# ---------------------------------------------------------------------------

def test_claude_md_still_points_at_delivery_guide():
    text = Path("CLAUDE.md").read_text(encoding="utf-8")
    assert "docs/guides/delivery_process.md" in text


# ---------------------------------------------------------------------------
# Regression-prone paths
# ---------------------------------------------------------------------------

def test_ticket_found_across_directories(tmp_path):
    tickets_root = tmp_path / TICKETS
    done_dir = tickets_root / "done"
    done_dir.mkdir(parents=True)
    _write_ticket(done_dir, "TCK-20260924-A", "ai", "Thing")
    found = pr_render.find_ticket_file("TCK-20260924-A", tickets_root)
    assert found is not None
    assert found.parent.name == "done"


def test_scope_tie_break_deterministic_and_reported(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "First")
    _write_ticket(tickets_root, "TCK-20260924-B", "observability", "Second")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-B: y"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md", "agent-working/tickets/TCK-20260924-B.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert result["title"].startswith("ai:")
    assert any("tie" in w for w in result["warnings"])


def test_why_section_uses_first_paragraph_only(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(
        tickets_root, "TCK-20260924-A", "ai", "Thing",
        completion_summary="Only the first paragraph should appear.\n\nThis second paragraph must not.",
    )
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert "Only the first paragraph should appear." in result["body"]
    assert "This second paragraph must not." not in result["body"]


# ---------------------------------------------------------------------------
# TCK-20260925-PR-RENDER-TABLE-CELL-NEWLINES — multi-line/`|` titles must not break the table
# ---------------------------------------------------------------------------

def test_multiline_title_with_pipe_collapses_to_one_row(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    multiline_title = "Report `gh`-calls-per-PR and subject traceability over a week range in one\ncommand, so this | epic's before/after is measured rather than asserted"
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", multiline_title)
    _write_ticket(tickets_root, "TCK-20260924-B", "ai", "Second thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-B: y"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md", "agent-working/tickets/TCK-20260924-B.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    body = result["body"]

    table_rows = [l for l in body.splitlines() if l.startswith("| TCK-")]
    assert len(table_rows) == 2  # AC1/AC3: exactly one line per ticket, no mid-cell break
    for row in table_rows:
        # AC2/AC3: split on pipes a markdown table parser would treat as separators (an escaped
        # `\|` is not one) — 3 cells means 2 leading/trailing empty segments plus 3 cell segments.
        columns = re.split(r"(?<!\\)\|", row)
        assert len(columns) == 5
    assert "Report `gh`-calls-per-PR and subject traceability over a week range in one command, " \
        "so this \\| epic's before/after is measured rather than asserted" in table_rows[0]
    # AC4: no content lost — every word from the original multi-line title is still present.
    for word in ("Report", "command,", "asserted"):
        assert word in table_rows[0]


def _two_ticket_runner(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "First thing")
    _write_ticket(tickets_root, "TCK-20260924-B", "ai", "Second thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-B: y"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md", "agent-working/tickets/TCK-20260924-B.md"]),
    ])
    return tickets_root, runner


def test_multi_ticket_without_theme_emits_hint_not_in_body(tmp_path):
    """TCK-20260930-PR-TITLE-THEME-FOR-BATCHES: a multi-ticket render with no --theme names the
    newest ticket in the title; the renderer says so. The hint is advisory and must not leak into
    the PR body or the warnings list (which render_body() can include)."""
    tickets_root, runner = _two_ticket_runner(tmp_path)
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert len(result["hints"]) == 1
    assert "--theme" in result["hints"][0] and "2 tickets" in result["hints"][0]
    assert "--theme" not in result["body"]
    assert result["hints"][0] not in result["warnings"]


def test_multi_ticket_with_theme_has_no_hint(tmp_path):
    tickets_root, runner = _two_ticket_runner(tmp_path)
    result = pr_render.render(theme="Batch headline", tickets_root=tickets_root, run_command=runner)
    assert result["hints"] == []
    assert result["title"] == "ai: Batch headline (2 tickets)"


def test_single_ticket_has_no_hint(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-EXAMPLE-ONE", "ai", "Do the example thing")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-EXAMPLE-ONE: do the thing"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-EXAMPLE-ONE.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert result["hints"] == []


def test_cli_prints_theme_hint_to_stderr_for_multi_ticket_without_theme(tmp_path, monkeypatch, capsys):
    tickets_root, runner = _two_ticket_runner(tmp_path)
    real_render = pr_render.render
    monkeypatch.setattr(
        pr_render, "render",
        lambda **kw: real_render(tickets_root=tickets_root, run_command=runner, **kw),
    )
    assert pr_render.main([]) == 0
    captured = capsys.readouterr()
    assert "HINT:" in captured.err and "--theme" in captured.err
    assert "HINT:" not in captured.out


def test_render_title_collapses_multiline_title_whitespace():
    """TCK-20260929-PR-RENDER-TITLE-NOT-WHITESPACE-COLLAPSED: render_title() must collapse a
    ticket's raw multi-line `## Title` prose the same way _render_table_cell()/`## What landed`
    already do -- a multi-line string is not a valid `gh pr create --title` value. Fails on the
    pre-fix code (result contains a literal newline)."""
    multiline_title = "Working-log consolidation reads pending shards from the script's own\ncheckout but appends the rows to the caller's cwd-relative CSV."
    title = pr_render.render_title([{"title": multiline_title}], scope="observability")
    assert "\n" not in title
    assert title == (
        "observability: Working-log consolidation reads pending shards from the script's own "
        "checkout but appends the rows to the caller's cwd-relative CSV. (1 ticket)"
    )
    # AC2: no content lost.
    for word in ("Working-log", "checkout", "CSV."):
        assert word in title


def test_no_write_side_effect(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    before = subprocess.run(["git", "status", "--short"], capture_output=True, text=True).stdout
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    pr_render.render(tickets_root=tickets_root, run_command=runner)
    after = subprocess.run(["git", "status", "--short"], capture_output=True, text=True).stdout
    assert before == after


# ---------------------------------------------------------------------------
# TCK-20260927-PR-RENDER-CHECK-ALWAYS-DIFFERS — section-aware --check + Known-gaps run-on fix
# ---------------------------------------------------------------------------

def _rendered_and_hand_filled_live(tmp_path, run_command_rules):
    """Renders once, then returns a live body with `## Review notes` hand-filled -- the shape
    every real PR has (AC1's premise)."""
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner(run_command_rules)
    rendered = pr_render.render(tickets_root=tickets_root, run_command=runner)
    live_body = rendered["body"].replace(
        pr_render._REVIEW_NOTES_PLACEHOLDER,
        "Looked closely at the edge case; nothing else to flag.",
    )
    return tickets_root, rendered, live_body


def test_check_ac1_matches_despite_hand_filled_review_notes(tmp_path):
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)
    assert live_body != rendered["body"]  # sanity: genuinely different strings

    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": live_body}), "")),
        *rules,
    ])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is True
    assert result["differing_sections"] == []
    assert result["review_notes_hand_filled"] is True


def test_check_ac2_names_the_differing_section(tmp_path):
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)
    # Simulate drift: a ticket closed since the live body's ## Tickets table was written.
    drifted_live_body = live_body.replace("| standard |", "| hotfix |")
    assert drifted_live_body != live_body

    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": drifted_live_body}), "")),
        *rules,
    ])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is False
    assert "## Tickets" in result["differing_sections"]
    # AC3: distinguishable from Review notes' expected, non-failing difference.
    assert result["review_notes_hand_filled"] is True


def test_check_ac3_result_shape_distinguishes_pass_from_real_drift(tmp_path):
    """Both outcomes are readable from the result dict alone -- no diff-text parsing needed."""
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)

    def check(body):
        runner = FakeRunner([
            (lambda cmd: cmd[:2] == ["gh", "pr"], CommandResult(0, json.dumps({"title": rendered["title"], "body": body}), "")),
            *rules])
        return pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)

    passed, drifted = check(live_body), check(live_body.replace("| standard |", "| hotfix |"))
    assert passed["matches"] is True and passed["differing_sections"] == []
    assert drifted["matches"] is False and drifted["differing_sections"] == ["## Tickets"]


def test_check_unexpected_live_section_not_a_failure(tmp_path):
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)
    live_body_with_extra = live_body + "\n\n## Extra thoughts\nSomething the author added by hand.\n"

    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": live_body_with_extra}), "")),
        *rules,
    ])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is True
    assert "## Extra thoughts" in result["unexpected_sections"]


def test_check_missing_live_section_reported_not_crashed(tmp_path):
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)
    lines = live_body.splitlines()
    why_start = next(i for i, l in enumerate(lines) if l.strip() == "## Problem")
    verification_start = next(i for i, l in enumerate(lines) if l.strip() == "## Change")
    live_body_missing_why = "\n".join(lines[:why_start] + lines[verification_start:])

    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": live_body_missing_why}), "")),
        *rules,
    ])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is False
    assert "## Problem" in result["differing_sections"]


def test_check_still_exits_zero_and_writes_nothing_on_a_real_difference(tmp_path, monkeypatch):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": "different", "body": "different"}), "")),
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    monkeypatch.setattr(pr_render, "default_run_command", runner)
    monkeypatch.setattr(pr_render, "_DEFAULT_TICKETS_ROOT", tickets_root)
    before = subprocess.run(["git", "status", "--short"], capture_output=True, text=True).stdout
    exit_code = pr_render.main(["--check", "--json"])
    after = subprocess.run(["git", "status", "--short"], capture_output=True, text=True).stdout
    assert exit_code == 0
    assert before == after


def test_known_gap_two_tickets_render_as_separate_tagged_entries_not_run_on(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(
        tickets_root, "TCK-20260924-A", "ai", "First thing",
        test_summary="`scan_a` FAIL — narrow reason for ticket A.",
    )
    _write_ticket(
        tickets_root, "TCK-20260924-B", "ai", "Second thing",
        test_summary="`scan_b` FAIL — unrelated narrow reason for ticket B.",
    )
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-B: y"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md", "agent-working/tickets/TCK-20260924-B.md"]),
    ])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    body = result["body"]

    ver = _section(body, "## Verification").splitlines()
    a_block = ver[ver.index("**TCK-20260924-A**:"):ver.index("**TCK-20260924-B**:")]
    b_block = ver[ver.index("**TCK-20260924-B**:"):]
    # Each ticket's own FAIL line sits in its own tagged block, never glued into one run-on line.
    assert any("scan_a" in l for l in a_block) and not any("scan_b" in l for l in a_block)
    assert any("scan_b" in l for l in b_block) and not any("scan_a" in l for l in b_block)


# ---------------------------------------------------------------------------
# TCK-20260927-PR-RENDER-NO-RECORDED-TICKET-EXCLUSION
# ---------------------------------------------------------------------------

def _three_ticket_fixture(tmp_path, subdir="tickets", b_changed=False):
    """Three discovered tickets, one of which (B) is the 'phantom' shape from the real PR #251
    finding: named in a commit subject but never changed on the branch (its file still exists,
    e.g. already merged in a prior PR)."""
    tickets_root = tmp_path / subdir
    tickets_root.mkdir(exist_ok=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "First thing")
    _write_ticket(tickets_root, "TCK-20260924-B", "ai", "Phantom thing, already closed elsewhere")
    _write_ticket(tickets_root, "TCK-20260924-C", "ai", "Third thing")
    runner = FakeRunner([
        _git_log_rule([
            "TCK-20260924-A: x", "TCK-20260924-B: mentioned as context", "TCK-20260924-C: z",
        ]),
        # B's file exists (found by find_ticket_file) but was never actually changed on this
        # branch -- the real PR #251 shape.
        _git_diff_rule(
            ["agent-working/tickets/TCK-20260924-A.md"]
            + (["agent-working/tickets/TCK-20260924-B.md"] if b_changed else [])
            + ["agent-working/tickets/TCK-20260924-C.md"]
        ),
    ])
    return tickets_root, runner


def test_ac1_excluded_ticket_omitted_from_title_and_all_five_sections(tmp_path):
    tickets_root, runner = _three_ticket_fixture(tmp_path)
    result = pr_render.render(
        tickets_root=tickets_root, run_command=runner,
        exclusions={"TCK-20260924-B": "already closed in a prior PR"},
    )
    body = result["body"]
    assert "(2 tickets)" in result["title"]
    # No per-ticket content bullet for the excluded ticket (the AC5 mismatch warning and the
    # exclusion comment itself both legitimately still name it elsewhere in the body).
    assert "- TCK-20260924-B:" not in body
    assert "- TCK-20260924-B Tests:" not in body
    assert "TCK-20260924-A" in body and "TCK-20260924-C" in body
    assert "Closes: TCK-20260924-A, TCK-20260924-C" in body
    # The exclusion itself is recorded in the body as a comment, for --check to read back later.
    assert pr_render.render_exclusion_comment(
        "TCK-20260924-B", "already closed in a prior PR"
    ) in body


def test_ac1_isolated_diff_shape_matches_the_bug_that_found_this(tmp_path):
    """Same isolated-diff method that found the original bug: compare a fully-excluded render
    against the untouched full render and confirm exactly the expected sections differ (because
    the ticket count genuinely changed), not more and not fewer. B is a changed ticket here: an
    unchanged (cited-only) one is now left out automatically, see the cited-only tests below."""
    tickets_root, runner = _three_ticket_fixture(tmp_path, b_changed=True)
    full = pr_render.render(tickets_root=tickets_root, run_command=runner)
    excluded = pr_render.render(
        tickets_root=tickets_root, run_command=runner,
        exclusions={"TCK-20260924-B": "already closed in a prior PR"},
    )
    sections = pr_render.load_template()
    comparison = pr_render.compare_generated_body(excluded["body"], full["body"], sections)
    assert set(comparison["differing_sections"]) == {
        "## Summary", "## Problem", "## Change", "## Behaviour change", "## Verification", "## Revert path", "## Tickets", "Closes:",
    }


def test_ac2_check_matches_when_live_body_already_reflects_its_own_recorded_exclusion(tmp_path):
    tickets_root, runner_for_render = _three_ticket_fixture(tmp_path)
    rendered_with_exclusion = pr_render.render(
        tickets_root=tickets_root, run_command=runner_for_render,
        exclusions={"TCK-20260924-B": "already closed in a prior PR"},
    )
    # Live body = exactly what an operator would have gotten from the first render above, with
    # Review notes hand-filled (the real shape of every live PR).
    live_body = rendered_with_exclusion["body"].replace(
        pr_render._REVIEW_NOTES_PLACEHOLDER, "Checked the exclusion by hand; looks right.",
    )
    tickets_root2, runner_for_check = _three_ticket_fixture(tmp_path)
    check_runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({
             "title": rendered_with_exclusion["title"], "body": live_body,
         }), "")),
        *runner_for_check.rules,
    ])
    result = pr_render.check_against_live(run_command=check_runner, tickets_root=tickets_root2)
    assert result["matches"] is True
    assert result["differing_sections"] == []
    assert result["review_notes_hand_filled"] is True


def test_ac3_check_with_no_operator_flags_reproduces_recorded_exclusion_from_live_body_alone(tmp_path):
    """No `exclusions` kwarg passed to check_against_live() at all -- the exclusion is read
    purely from the fetched live body, proving the record doesn't depend on any caller-remembered
    state."""
    tickets_root, runner = _three_ticket_fixture(tmp_path)
    exclusions = {"TCK-20260924-B": "already closed in a prior PR"}
    rendered_with_exclusion = pr_render.render(
        tickets_root=tickets_root, run_command=runner, exclusions=exclusions,
    )
    live_body = rendered_with_exclusion["body"].replace(
        pr_render._REVIEW_NOTES_PLACEHOLDER, "Reviewed.",
    )
    tickets_root2, runner2 = _three_ticket_fixture(tmp_path)
    check_runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({
             "title": rendered_with_exclusion["title"], "body": live_body,
         }), "")),
        *runner2.rules,
    ])
    # No `exclusions=` kwarg here at all.
    result = pr_render.check_against_live(run_command=check_runner, tickets_root=tickets_root2)
    assert result["matches"] is True


def test_ac4_excluding_a_ticket_not_in_the_discovered_set_is_reported(tmp_path):
    tickets_root, runner = _three_ticket_fixture(tmp_path, b_changed=True)
    result = pr_render.render(
        tickets_root=tickets_root, run_command=runner,
        exclusions={"TCK-99999999-NOT-DISCOVERED": "typo'd id"},
    )
    assert any(
        "TCK-99999999-NOT-DISCOVERED" in w and "no effect" in w for w in result["warnings"]
    )
    # Real 3 tickets still render, unaffected.
    assert "(3 tickets)" in result["title"]


def test_ac5_mismatch_warning_still_fires_with_an_exclusion_recorded_for_it(tmp_path):
    """Recording an exclusion for the exact ticket causing the commit-subject/changed-file
    mismatch must not suppress the underlying disagreement diagnostic -- it's a presentation
    choice, not a resolution of the diagnostic."""
    tickets_root, runner = _three_ticket_fixture(tmp_path)
    result = pr_render.render(
        tickets_root=tickets_root, run_command=runner,
        exclusions={"TCK-20260924-B": "already closed in a prior PR"},
    )
    assert any(
        "mismatch" in w and "TCK-20260924-B" in w for w in result["warnings"]
    )


def test_ac6_no_exclusions_output_byte_identical_to_before_this_ticket(tmp_path):
    tickets_root, runner = _three_ticket_fixture(tmp_path)
    with_default = pr_render.render(tickets_root=tickets_root, run_command=runner)
    tickets_root2, runner2 = _three_ticket_fixture(tmp_path)
    with_explicit_none = pr_render.render(
        tickets_root=tickets_root2, run_command=runner2, exclusions=None,
    )
    assert with_default["body"] == with_explicit_none["body"]
    assert "pr-render:exclude" not in with_default["body"]


def test_ac7_two_or_more_discovered_tickets_one_excluded_all_sections_agree(tmp_path):
    tickets_root, runner = _three_ticket_fixture(tmp_path)
    result = pr_render.render(
        tickets_root=tickets_root, run_command=runner,
        exclusions={"TCK-20260924-B": "already closed in a prior PR"},
    )
    body = result["body"]

    # No per-ticket content bullet/row for the excluded ticket in any of the four content
    # sections. The excluded ticket's ID CAN legitimately still appear inside "## Verification"'s
    # own "Discovery warnings" line (AC5: the underlying commit-subject/changed-file mismatch
    # diagnostic must still fire and name it) -- that is a required exception, not a leak.
    assert "- TCK-20260924-B:" not in body
    assert "TCK-20260924-B:" not in body.split("## Tickets")[1].split("## Review notes")[0]
    assert "**TCK-20260924-B**" not in body
    assert "- TCK-20260924-B Tests:" not in body
    verification_section = body.split("## Verification")[1].split("## Review notes")[0]
    assert "TCK-20260924-B" in verification_section  # required: the AC5 mismatch warning
    assert "- TCK-20260924-B Tests:" not in verification_section  # but no per-ticket test bullet
    assert "TCK-20260924-B" not in body.split("Closes:")[1].split("\n")[0]
    assert "(2 tickets)" in result["title"]


def test_extract_recorded_exclusions_round_trip_with_punctuation_in_reason():
    comment = pr_render.render_exclusion_comment(
        "TCK-20260924-A", "closed in #250 - named only as context, not a real change"
    )
    parsed = pr_render.extract_recorded_exclusions(comment)
    assert parsed == {"TCK-20260924-A": "closed in #250 - named only as context, not a real change"}


def test_extract_recorded_exclusions_finds_multiple():
    body = "\n".join([
        pr_render.render_exclusion_comment("TCK-20260924-A", "reason one"),
        "some other body text",
        pr_render.render_exclusion_comment("TCK-20260924-B", "reason two"),
    ])
    parsed = pr_render.extract_recorded_exclusions(body)
    assert parsed == {"TCK-20260924-A": "reason one", "TCK-20260924-B": "reason two"}


def test_extract_recorded_exclusions_empty_on_body_with_no_comments():
    assert pr_render.extract_recorded_exclusions("just a normal PR body\nwith no markers") == {}


def test_cli_exclude_ticket_and_reason_must_pair_up(capsys):
    """The length mismatch is caught before any git/gh call is ever made."""
    exit_code = pr_render.main(["--exclude-ticket", "TCK-20260924-A"])
    assert exit_code == 1
    assert "same number of times" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Design-peer review finding, pre-PR (same ticket): a reason containing an unescaped `"` silently
# truncates the recorded reason and drops the exclusion entirely on the next round-trip -- exactly
# the "silent, unexplained drift" symptom this ticket exists to fix, one level down. Fixed by
# validating at render_exclusion_comment()'s single write path.
# ---------------------------------------------------------------------------

def test_reason_with_double_quote_is_rejected_not_silently_corrupted():
    with pytest.raises(ValueError, match="double quote"):
        pr_render.render_exclusion_comment("TCK-20260924-A", 'named as "context" only')


def test_reason_with_html_comment_close_is_rejected_not_silently_corrupted():
    with pytest.raises(ValueError, match="-->"):
        pr_render.render_exclusion_comment("TCK-20260924-A", "closed --> already, no action needed")


def test_reason_with_double_quote_via_render_surfaces_as_a_clean_cli_error(tmp_path):
    """The validation protects every call path, not just a CLI-level flag check -- exercised here
    through render()'s own normal call chain (render() -> render_body() ->
    render_exclusion_comment()), the same path a bad --exclude-reason value or a bad
    programmatic `exclusions` dict would take."""
    tickets_root, runner = _three_ticket_fixture(tmp_path)
    with pytest.raises(ValueError, match="double quote"):
        pr_render.render(
            tickets_root=tickets_root, run_command=runner,
            exclusions={"TCK-20260924-B": 'named as "context" only'},
        )


def _render_one_in(tmp_path, subdir):
    tickets_root = tmp_path / TICKETS
    (tickets_root / subdir).mkdir(parents=True)
    (tickets_root / "todos").mkdir(parents=True, exist_ok=True)
    _write_ticket(tickets_root / subdir, "TCK-20260924-A", "ai", "Closed thing")
    _write_ticket(tickets_root / "todos", "TCK-20260924-FOLLOWUP", "ai", "Filed follow-up")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-FOLLOWUP: file the follow-up"]),
        _git_diff_rule([f"{posix(TICKETS)}/{subdir}/TCK-20260924-A.md", f"{posix(TICKETS)}/todos/TCK-20260924-FOLLOWUP.md"]),
    ])
    return pr_render.render(tickets_root=tickets_root, run_command=runner)


def test_a_ticket_filed_under_todos_is_left_out_of_closes_with_a_warning(tmp_path):
    result = _render_one_in(tmp_path, "done")
    assert "TCK-20260924-A" in result["body"]
    assert "TCK-20260924-FOLLOWUP" not in result["body"].split("Closes:")[-1]
    assert any("TCK-20260924-FOLLOWUP" in w and "todos/" in w for w in result["warnings"])
    # the follow-up must not shape the title either
    assert result["title"] == "ai: Closed thing (1 ticket)"


def _render_dup_in(tmp_path, open_dir):
    """TCK-20261101-PR-RENDER-LEAVES-OUT-A-TICKET-IN-TWO-STATUS-FOLDERS: DUP has an unchanged-from-main done/ copy and an
    open copy the branch adds, so the ID counts as changed while find_ticket_file's sorted-first pick is the done/ one."""
    tickets_root = tmp_path / TICKETS
    for sub in ("done", open_dir):
        (tickets_root / sub).mkdir(parents=True, exist_ok=True)
    _write_ticket(tickets_root / "done", "TCK-20260924-A", "ai", "Closed thing")
    _write_ticket(tickets_root / "done", "TCK-20260924-DUP", "ai", "Closed copy")
    _write_ticket(tickets_root / open_dir, "TCK-20260924-DUP", "ai", "Open copy")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: x", "TCK-20260924-DUP: y"]),
        _git_diff_rule([f"{posix(TICKETS)}/done/TCK-20260924-A.md", f"{posix(TICKETS)}/{open_dir}/TCK-20260924-DUP.md"]),
    ])
    return pr_render.render(tickets_root=tickets_root, run_command=runner)


@pytest.mark.parametrize("open_dir", ["todos", "inprogress"])
def test_a_ticket_in_done_and_an_open_folder_is_left_out_of_closes_with_a_warning(tmp_path, open_dir):
    result = _render_dup_in(tmp_path, open_dir)
    assert "TCK-20260924-A" in result["body"]
    assert "TCK-20260924-DUP" not in result["body"].split("Closes:")[-1]
    assert any("TCK-20260924-DUP" in w and "done/" in w and f"{open_dir}/" in w for w in result["warnings"])
    assert result["title"] == "ai: Closed thing (1 ticket)"


def test_a_ticket_only_in_done_and_changed_is_still_listed(tmp_path):
    result = _render_one_in(tmp_path, "done")
    assert "TCK-20260924-A" in result["body"].split("Closes:")[-1]
    assert not any("TCK-20260924-A:" in w for w in result["warnings"])


def test_a_pr_whose_every_ticket_is_still_open_renders_nothing_and_says_why(tmp_path):
    result = _render_one_in(tmp_path, "inprogress")
    assert any("TCK-20260924-A" in w and "inprogress/" in w for w in result["warnings"])
    assert result["body"] is None and "no tickets discovered" in result["warnings"]
    # control: the same ticket under done/ is listed (see the todos test above)


def test_a_ticket_directly_under_the_root_stays_listed(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-FLAT", "ai", "Flat")
    runner = FakeRunner([_git_log_rule(["TCK-20260924-FLAT: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-FLAT.md"])])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert "TCK-20260924-FLAT" in result["body"] and result["warnings"] == []


# ---------------------------------------------------------------------------
# A ticket only CITED by a commit subject, and a branch that closes no ticket
# ---------------------------------------------------------------------------

def test_a_ticket_cited_but_not_changed_is_left_out_of_closes_automatically(tmp_path):
    tickets_root, runner = _three_ticket_fixture(tmp_path)  # B is cited-only (the PR #251 shape)
    result = pr_render.render(tickets_root=tickets_root, run_command=runner)
    assert "(2 tickets)" in result["title"]
    assert "TCK-20260924-B" not in result["body"].split("Closes:")[-1]
    assert any("TCK-20260924-B" in w and "cited, not closed" in w for w in result["warnings"])


def _docs_only_runner(subjects):
    return FakeRunner([
        _git_log_rule(subjects),
        _git_diff_rule(["docs/world_rules/foundations/state-ownership.md", "agent-working/stored_artifacts/X/evidence.jsonl"]),
    ])


def test_a_docs_only_branch_citing_a_closed_ticket_renders_a_ticketless_body(tmp_path):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    _write_ticket(tickets_root / "done", "TCK-20260924-A", "ai", "Already closed upstream")
    result = pr_render.render(
        tickets_root=tickets_root, run_command=_docs_only_runner(["TCK-20260924-A: follow-up evidence"]),
        theme="Record the derived-stat ownership evidence", scope="ai", why="Evidence for a closed ticket.",
    )
    assert result["title"] == "ai: Record the derived-stat ownership evidence (no tickets)"
    body = result["body"]
    assert body.rstrip().endswith("Closes: (none)")
    assert "TCK-20260924-A" not in body.split("Closes:")[-1]
    assert "Changed files" not in body and "foundations/" not in body  # no file list, even ticketless
    assert "## Summary\nRecord the derived-stat ownership evidence" in body
    assert "## Problem\nEvidence for a closed ticket." in body


def test_a_ticketless_branch_without_theme_scope_and_why_says_what_to_pass(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    result = pr_render.render(tickets_root=tickets_root, run_command=_docs_only_runner([]))
    assert result["title"] is None and result["body"] is None
    assert any("--theme" in w and "--scope" in w and "--why" in w for w in result["warnings"])


def test_a_ticketless_branch_with_an_unregistered_scope_is_reported_not_defaulted(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    result = pr_render.render(
        tickets_root=tickets_root, run_command=_docs_only_runner([]),
        theme="t", scope="not-a-layer", why="w",
    )
    assert result["title"] == "not-a-layer: t (no tickets)"
    assert any("not-a-layer" in w and "not in" in w for w in result["warnings"])


def test_check_matches_a_ticketless_body_when_given_the_same_flags(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    kw = dict(theme="Record evidence", scope="ai", why="Because.")
    rendered = pr_render.render(tickets_root=tickets_root, run_command=_docs_only_runner([]), **kw)
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": rendered["body"]}), "")),
        _git_log_rule([]),
        _git_diff_rule(["docs/world_rules/foundations/state-ownership.md", "agent-working/stored_artifacts/X/evidence.jsonl"]),
    ])
    assert pr_render.check_against_live(run_command=runner, tickets_root=tickets_root, **kw)["matches"] is True


def test_a_pure_folder_rename_of_tickets_is_not_a_changed_ticket(tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "T")
    old_root = tmp_path / "old_root"
    old_root.mkdir()
    (old_root / "TCK-20260101-MOVED.md").write_text("moved\n")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    git("branch", "base")
    live = tmp_path / TICKETS
    live.parent.mkdir(parents=True, exist_ok=True)
    git("mv", "old_root", str(TICKETS))
    (live / "TCK-20260102-EDITED.md").write_text("new\n")
    git("add", "-A")
    git("commit", "-q", "-m", "move and add")

    def run(command):
        done = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
        return pr_render.CommandResult(done.returncode, done.stdout, done.stderr)

    assert pr_render.discover_changed_ticket_ids(run, base_ref="base") == ["TCK-20260102-EDITED"]


# --- TCK-20261008-PR-RENDER-TICKETLESS-DROPS-EXCLUSION ---------------------------------------------

_ALL_EXCLUDED = {"TCK-20260924-A": "closed epic, record-only append", "TCK-20260924-B": "already closed upstream"}


def _all_excluded_fixture(tmp_path):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    _write_ticket(tickets_root / "done", "TCK-20260924-A", "ai", "Closed epic")
    _write_ticket(tickets_root / "done", "TCK-20260924-B", "ai", "Closed other")
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-A: evidence", "TCK-20260924-B: more evidence"]),
        _git_diff_rule(["docs/world_rules/foundations/state-ownership.md"]),
    ])
    return tickets_root, runner


def test_ticketless_render_with_every_ticket_excluded_records_each_exclusion(tmp_path):
    tickets_root, runner = _all_excluded_fixture(tmp_path)
    result = pr_render.render(
        tickets_root=tickets_root, run_command=runner, exclusions=_ALL_EXCLUDED,
        theme="Record evidence", scope="ai", why="Because.",
    )
    body = result["body"]
    assert "Closes: (none)" in body
    for ticket_id, reason in _ALL_EXCLUDED.items():
        assert pr_render.render_exclusion_comment(ticket_id, reason) in body
    assert pr_render.extract_recorded_exclusions(body) == _ALL_EXCLUDED


def test_check_matches_a_ticketless_body_that_recorded_its_exclusions(tmp_path):
    tickets_root, runner = _all_excluded_fixture(tmp_path)
    kw = dict(theme="Record evidence", scope="ai", why="Because.")
    rendered = pr_render.render(tickets_root=tickets_root, run_command=runner, exclusions=_ALL_EXCLUDED, **kw)
    check_runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": rendered["body"]}), "")),
        *runner.rules,
    ])
    result = pr_render.check_against_live(run_command=check_runner, tickets_root=tickets_root, **kw)
    assert result["matches"] is True


def test_ticketless_body_without_exclusions_is_unchanged(tmp_path):
    sections = pr_render.load_template()
    plain = pr_render.render_ticketless_body("t", "w", ["a/x.md"], sections, [])
    assert plain == pr_render.render_ticketless_body("t", "w", ["a/x.md"], sections, [], exclusions=None)
    assert plain == pr_render.render_ticketless_body("t", "w", ["a/x.md"], sections, [], exclusions={})
    assert "pr-render:exclude" not in plain and plain.rstrip().endswith("Closes: (none)")


# ---------------------------------------------------------------------------
# TCK-20261009-PR-RENDER-RAW-PROBE-OUTPUT-ADVISORY
# ---------------------------------------------------------------------------

def _probe(root: Path, rel: str, size: int) -> str:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return rel


def test_raw_probe_output_above_the_threshold_gives_one_warning_with_count_size_and_top_paths(tmp_path):
    base = "agent-working/stored_artifacts/TCK-1/probes/"
    files = [_probe(tmp_path, f"{base}run_{i}.jsonl", (i + 1) * 40 * 1024) for i in range(7)]
    warning = pr_render.raw_output_warning(files, root=tmp_path)
    assert warning.startswith("raw output: 7 file(s), 1120 KB")
    assert warning.count("run_") == 5, "up to the 5 largest paths"
    assert f"{base}run_6.jsonl (280 KB)" in warning and "run_0.jsonl" not in warning
    assert "keep only files a ticket cites; summarize the rest in investigation.md" in warning


def test_raw_probe_output_at_or_below_the_threshold_gives_no_warning(tmp_path):
    f = _probe(tmp_path, "agent-working/stored_artifacts/TCK-1/probes/a.jsonl", pr_render.RAW_OUTPUT_WARN_BYTES)
    assert pr_render.raw_output_warning([f], root=tmp_path) is None


def test_scripts_and_summaries_never_count_toward_the_threshold_but_files_outside_probes_do(tmp_path):
    base = "agent-working/stored_artifacts/TCK-1/"
    files = [_probe(tmp_path, f"{base}probes/{name}", 300 * 1024) for name in ("p.py", "p.sh", "summary.md", "notes.txt", "P.PY")]
    files += [_probe(tmp_path, "tools/probes/raw.jsonl", 300 * 1024)]  # not under stored_artifacts
    assert pr_render.raw_output_warning(files, root=tmp_path) is None


@pytest.mark.parametrize("where", ["evidence/out.jsonl", "out.jsonl", "deep/er/out.json", "probes/out.jsonl"])
def test_more_than_the_threshold_of_raw_output_anywhere_under_stored_artifacts_warns(tmp_path, where):
    f = _probe(tmp_path, f"agent-working/stored_artifacts/TCK-1/{where}", 300 * 1024)
    warning = pr_render.raw_output_warning([f], root=tmp_path)
    assert warning is not None and f"{f} (300 KB)" in warning and "the whole folder" in warning


def test_the_totals_count_scripts_and_summaries_but_a_deleted_file_counts_for_nothing(tmp_path):
    base = "agent-working/stored_artifacts/TCK-1/"
    files = [_probe(tmp_path, f"{base}evidence/big.jsonl", 300 * 1024), _probe(tmp_path, f"{base}plan.md", 10 * 1024),
             _probe(tmp_path, f"{base}run.py", 10 * 1024), f"{base}gone.jsonl"]
    warning = pr_render.raw_output_warning(files, root=tmp_path)
    assert "raw output: 1 file(s), 300 KB" in warning
    assert "all stored_artifacts in this PR: 3 file(s), 320 KB" in warning


def test_the_advisory_reads_the_three_dot_list_so_a_file_only_main_changed_is_not_counted(tmp_path, monkeypatch):
    template_path = Path(pr_render._DEFAULT_TEMPLATE_PATH).resolve()
    layers = REAL_LAYER_REGISTRY.resolve()
    monkeypatch.chdir(tmp_path)
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-EXAMPLE-ONE", "ai", "Do the example thing")
    only_main = _probe(tmp_path, "agent-working/stored_artifacts/TCK-9/evidence/main_only.jsonl", 300 * 1024)
    seen = []

    def runner(cmd, timeout=30):
        seen.append(cmd)
        if cmd[:2] == ["git", "log"]:
            return CommandResult(0, "TCK-20260924-EXAMPLE-ONE: x\n", "")
        two_dot = cmd[-1].endswith("..HEAD") and "..." not in cmd[-1]
        names = ["agent-working/tickets/TCK-20260924-EXAMPLE-ONE.md"] + ([only_main] if two_dot else [])
        return CommandResult(0, "\n".join(names) + "\n", "")

    result = pr_render.render(tickets_root=tickets_root, run_command=runner, template_path=template_path, layer_registry_path=layers)
    assert not any(w.startswith("raw output") for w in result["warnings"])
    assert any(c[:3] == ["git", "diff", "--name-only"] and c[-1].endswith("...HEAD") for c in seen)


def test_a_deleted_probe_file_counts_for_nothing(tmp_path):
    assert pr_render.raw_output_warning(["agent-working/stored_artifacts/TCK-1/probes/gone.jsonl"], root=tmp_path) is None


def test_render_adds_the_probe_warning_to_the_discovery_warnings_without_changing_the_title(tmp_path, monkeypatch):
    template_path = Path(pr_render._DEFAULT_TEMPLATE_PATH).resolve()
    layers = REAL_LAYER_REGISTRY.resolve()
    monkeypatch.chdir(tmp_path)
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-EXAMPLE-ONE", "ai", "Do the example thing")
    big = _probe(tmp_path, "agent-working/stored_artifacts/TCK-20260924-EXAMPLE-ONE/probes/out.jsonl", 300 * 1024)
    runner = FakeRunner([
        _git_log_rule(["TCK-20260924-EXAMPLE-ONE: do the thing"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-EXAMPLE-ONE.md", big]),
    ])
    with_probe = pr_render.render(tickets_root=tickets_root, run_command=runner, template_path=template_path, layer_registry_path=layers)
    assert sum(w.startswith("raw output") for w in with_probe["warnings"]) == 1
    assert "Discovery warnings" in with_probe["body"] and "raw output" in with_probe["body"]
    runner2 = FakeRunner([
        _git_log_rule(["TCK-20260924-EXAMPLE-ONE: do the thing"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-EXAMPLE-ONE.md"]),
    ])
    without = pr_render.render(tickets_root=tickets_root, run_command=runner2, template_path=template_path, layer_registry_path=layers)
    assert with_probe["title"] == without["title"]
    assert not any(w.startswith("raw output") for w in without["warnings"])


# ---------------------------------------------------------------------------
# TCK-20261031-GOVERNING-FILE-EDITS-VISIBLE-TO-OWNER: the governing-paths section
# ---------------------------------------------------------------------------

def _render_with_files(tmp_path, files):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md", *files])])
    return pr_render.render(tickets_root=tickets_root, run_command=runner), tickets_root, runner


def test_a_pr_touching_governing_paths_lists_them_high_in_the_body_with_the_limit(tmp_path):
    rendered, _, _ = _render_with_files(tmp_path, ["CLAUDE.md", ".github/workflows/test.yml", "tools/sessions/guard.py", "src/a.py"])
    body = rendered["body"]
    assert body.index("## Revert path") < body.index("## Governing paths touched") < body.index("## Tickets")
    for path in ("CLAUDE.md", ".github/workflows/test.yml", "tools/sessions/guard.py"):
        assert f"- `{path}`" in body
    assert "src/a.py" not in body.split("## Tickets")[0]
    assert "GitHub's files tab" in body and "plan section 28a" in body


def test_a_pr_touching_no_governing_path_has_no_such_section(tmp_path):
    rendered, _, _ = _render_with_files(tmp_path, ["src/a.py", "frontend/src/hooks/useThing.ts", "docs/guides/x.md"])
    assert "Governing paths" not in rendered["body"]


def test_check_passes_with_the_governing_section_present_and_absent(tmp_path):
    for files in (["CLAUDE.md"], ["src/a.py"]):
        sub = tmp_path / ("with" if files == ["CLAUDE.md"] else "without")
        sub.mkdir()
        rendered, tickets_root, runner = _render_with_files(sub, files)
        live = rendered["body"].replace(pr_render._REVIEW_NOTES_PLACEHOLDER, "Looked.")
        runner.rules.insert(0, (lambda cmd: cmd[:2] == ["gh", "pr"],
                                CommandResult(0, json.dumps({"title": rendered["title"], "body": live}), "")))
        result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
        assert result["matches"] is True, (files, result)


def test_the_ticketless_body_lists_governing_paths_too(tmp_path):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    runner = FakeRunner([_git_log_rule(["no ticket here"]), _git_diff_rule([".claude/hooks/x.py"])])
    result = pr_render.render(tickets_root=tickets_root, run_command=runner, theme="t", scope="ai", why="w")
    assert "- `.claude/hooks/x.py`" in result["body"]


def _check_live(tmp_path, files, mutate):
    rendered, tickets_root, runner = _render_with_files(tmp_path, files)
    live = mutate(rendered["body"].replace(pr_render._REVIEW_NOTES_PLACEHOLDER, "Looked."))
    runner.rules.insert(0, (lambda cmd: cmd[:2] == ["gh", "pr"], CommandResult(0, json.dumps({"title": rendered["title"], "body": live}), "")))
    return pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)


def test_check_flags_a_live_body_that_lacks_the_section_when_the_diff_touches_a_governing_path(tmp_path):
    def drop(body):
        start, end = body.index("## Governing paths touched"), body.index("## Tickets")
        return body[:start] + body[end:]

    result = _check_live(tmp_path, [".github/workflows/test.yml"], drop)
    assert result["matches"] is False and result["differing_sections"] == ["## Governing paths touched"]


def test_check_flags_a_live_list_that_differs_from_the_diff(tmp_path):
    result = _check_live(tmp_path, ["CLAUDE.md", ".github/workflows/test.yml"], lambda b: b.replace("- `.github/workflows/test.yml`\n", ""))
    assert result["matches"] is False and result["differing_sections"] == ["## Governing paths touched"]


def test_check_gives_no_difference_when_nothing_governing_is_touched_and_the_section_is_absent(tmp_path):
    result = _check_live(tmp_path, ["src/a.py"], lambda b: b)
    assert result["matches"] is True and result["differing_sections"] == []



# ---- the governing list is the branch's own diff, and an unreadable diff is not "nothing touched" -----------------------

def _git_runner(repo):
    def run(cmd, timeout=30):
        r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
        return CommandResult(r.returncode, r.stdout, r.stderr)
    return run


def _commit(repo, rel, text, msg):
    path = Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    subprocess.run(["git", "add", rel], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg], cwd=repo, check=True)


def test_a_governing_path_changed_only_on_base_is_not_listed_for_a_branch_behind_main(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    _commit(repo, "README.md", "x", "init")
    subprocess.run(["git", "checkout", "-q", "-b", "feature"], cwd=repo, check=True)
    _commit(repo, "CLAUDE.md", "branch edit", "branch")
    subprocess.run(["git", "checkout", "-q", "main"], cwd=repo, check=True)
    _commit(repo, ".github/workflows/test.yml", "only main", "main moves on")
    subprocess.run(["git", "checkout", "-q", "feature"], cwd=repo, check=True)
    run = _git_runner(repo)
    files, ok = pr_render.discover_governing_files(run, "main")
    assert ok and files == ["CLAUDE.md"]
    assert pr_render.discover_changed_files(run, "main") == ["CLAUDE.md"]
    section = pr_render.render_governing_section(files, ok)
    assert "- `CLAUDE.md`" in section and ".github/workflows/test.yml" not in section


def test_an_unreadable_diff_shows_the_section_with_a_line_saying_so(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-A", "ai", "Thing")
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["git", "diff"] and any("..." in a for a in cmd), CommandResult(128, "", "fatal: bad revision")),
        _git_log_rule(["TCK-20260924-A: x"]),
        _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"]),
    ])
    body = pr_render.render(tickets_root=tickets_root, run_command=runner)["body"]
    assert "## Governing paths touched" in body and pr_render.GOVERNING_UNREADABLE in body
    assert pr_render.render_governing_section([], True) == ""  # a clean PR still shows nothing


def _patch_render(monkeypatch, tickets_root, runner):
    real_render = pr_render.render
    monkeypatch.setattr(
        pr_render, "render",
        lambda **kw: real_render(tickets_root=tickets_root, run_command=runner, **kw),
    )


def test_cli_warns_on_stderr_when_a_ticketless_branch_renders(tmp_path, monkeypatch, capsys):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    _patch_render(monkeypatch, tickets_root, _docs_only_runner([]))
    assert pr_render.main(["--theme", "t", "--scope", "ai", "--why", "w", "--json"]) == 0
    captured = capsys.readouterr()
    assert "Dependabot" in captured.err and "handover-transit" in captured.err and "PR Lifecycle" in captured.err
    assert captured.out.startswith("MARKER:") and "Dependabot" not in captured.out


def test_cli_does_not_warn_for_a_branch_that_closes_a_ticket(tmp_path, monkeypatch, capsys):
    tickets_root, runner = _two_ticket_runner(tmp_path)
    _patch_render(monkeypatch, tickets_root, runner)
    assert pr_render.main([]) == 0
    assert "Dependabot" not in capsys.readouterr().err


# ---------------------------------------------------------------------------
# TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE: template file, fillers, caps
# ---------------------------------------------------------------------------

_TPL_HEAD = "## Review notes\n{{hand_filled}}\n\nCloses: {{closes}}\n"


def _full_ticket(root, ticket_id="TCK-20261201-A", extra="", **sections):
    """A ticket with the PR-body fields; `sections` maps a heading to its text, `extra` is appended raw."""
    path = _write_ticket(root, ticket_id, "ai", "Thing")
    body = path.read_text(encoding="utf-8")
    for heading, text in sections.items():
        body += f"\n## {heading}\n{text}\n"
    path.write_text(body + extra, encoding="utf-8")
    return path


def _render_tickets(tmp_path, ids, files=None, template=None, **kw):
    root = tmp_path / TICKETS
    root.mkdir(parents=True, exist_ok=True)
    runner = FakeRunner([
        _git_log_rule([f"{i}: x" for i in ids]),
        _git_diff_rule([f"agent-working/tickets/{i}.md" for i in ids] + (files or [])),
    ])
    extra = {"template_path": template} if template else {}
    return pr_render.render(tickets_root=root, run_command=runner, **extra, **kw)


def test_t1_template_parsing_reads_order_caps_and_optional_sections_from_the_file():
    sections = pr_render.load_template()
    assert [s.heading for s in sections][:7] == [
        "## Summary", "## Problem", "## Change", "## Behaviour change", "## SimQ coverage", "## Verification", "## Revert path"]
    assert {s.heading: s.cap for s in sections if s.cap} == {
        "## Summary": 2, "## Problem": 4, "## Change": 4, "## Behaviour change": 3, "## Verification": 3, "## Revert path": 2}
    assert [s.heading for s in sections if s.optional] == ["## Governing paths touched", "## Filed tickets"]


@pytest.mark.parametrize("text, message", [
    ("## A\n{{nope}}\n" + _TPL_HEAD, "unknown filler"),
    ("## Summary\n{{summary}}\n\nCloses: {{closes}}\n", "no ## Review notes"),
    ("## Summary\n{{summary}}\n\n## Review notes\n{{hand_filled}}\n", "no Closes:"),
    ("## Summary\n{{summary|lines=0}}\n" + _TPL_HEAD, "positive integer"),
    ("## Summary\n{{summary|lines=x}}\n" + _TPL_HEAD, "positive integer"),
    ("## Summary\n## Problem\n{{problem}}\n" + _TPL_HEAD, "no {{filler}}"),
])
def test_t1_a_malformed_template_raises_template_error(text, message):
    with pytest.raises(pr_render.TemplateError, match=re.escape(message)):
        pr_render.parse_template(text)


def test_simq_coverage_renders_na_without_src_and_unfilled_with_it(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    _full_ticket(tmp_path / TICKETS, Problem="a")
    docs_only = _render_tickets(tmp_path, ["TCK-20261201-A"], files=["docs/guides/x.md"])["body"]
    assert "## SimQ coverage\nn/a: no src/ change\n" in docs_only
    with_src = _render_tickets(tmp_path, ["TCK-20261201-A"], files=["src/core/x.py"])["body"]
    assert f"## SimQ coverage\n{pr_render.SIMQ_PLACEHOLDER}\n" in with_src
    assert "n/a: no src/ change" not in with_src


def test_simq_coverage_ticketless_render_follows_the_same_rule(tmp_path):
    for files, expected in ((["docs/a.md"], "n/a: no src/ change"), (["src/a.py"], pr_render.SIMQ_PLACEHOLDER)):
        runner = FakeRunner([_git_log_rule([]), _git_diff_rule(files)])
        body = pr_render.render(tickets_root=tmp_path / TICKETS, run_command=runner, theme="t", scope="ai", why="w")["body"]
        assert f"## SimQ coverage\n{expected}\n" in body


def test_check_ignores_a_hand_written_simq_section_but_compares_the_na_text():
    sections = pr_render.load_template()
    rendered_src = f"## SimQ coverage\n{pr_render.SIMQ_PLACEHOLDER}\n\nCloses: X"
    assert "## SimQ coverage" not in pr_render.compare_generated_body(
        "## SimQ coverage\nnone, on purpose, because no behaviour change\n\nCloses: X", rendered_src, sections)["differing_sections"]
    rendered_na = "## SimQ coverage\nn/a: no src/ change\n\nCloses: X"
    assert "## SimQ coverage" in pr_render.compare_generated_body(
        "## SimQ coverage\nsomething else\n\nCloses: X", rendered_na, sections)["differing_sections"]


def test_t2_reordering_or_recapping_in_a_template_needs_no_code_change(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    _full_ticket(tmp_path / TICKETS, Problem="a\nb\nc\nd")
    swapped = tmp_path / "swapped.md"
    swapped.write_text("## Problem\n{{problem|lines=2}}\n\n## Summary\n{{summary|lines=2}}\n\n" + _TPL_HEAD)
    body = _render_tickets(tmp_path, ["TCK-20261201-A"], template=swapped)["body"]
    assert body.index("## Problem") < body.index("## Summary")
    assert "a\nb\n… (full text:" in body and "c\nd" not in body  # the cap 2 in the file, not in the code


def test_t3_no_what_landed_or_why_and_missing_fields_render_none_recorded(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    _write_ticket(tmp_path / TICKETS, "TCK-20261201-A", "ai", "Thing")
    body = _render_tickets(tmp_path, ["TCK-20261201-A"])["body"]
    assert "## What landed" not in body and "## Why" not in body
    for heading in ("## Problem", "## Change", "## Revert path"):
        assert _section(body, heading).strip() == "(none recorded)"


def test_t4_caps_cut_a_long_section_with_a_pointer_and_leave_a_short_one_alone(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    ten = "\n".join(f"line {i}" for i in range(10))
    path = _full_ticket(tmp_path / TICKETS, Problem=ten, **{"Revert Path": "one\ntwo"})
    body = _render_tickets(tmp_path, ["TCK-20261201-A"])["body"]
    problem = _section(body, "## Problem").strip().splitlines()
    assert problem[:4] == ["line 0", "line 1", "line 2", "line 3"] and len(problem) == 5
    assert problem[4] == f"… (full text: {posix(path)} ## Problem)"
    revert = _section(body, "## Revert path").strip()
    assert revert == "one\ntwo" and "full text" not in revert
    assert pr_render._line_cost(" ".join(["word"] * 60)) == 2  # a 300-character line wraps at 160, so counts as 2 lines (written as one)


def test_t5_a_fenced_block_becomes_a_placeholder_and_change_has_no_file_list(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    _full_ticket(tmp_path / TICKETS, Approach="Guard it.\n```python\nx = 1\nsecret = 2\n```\nDone.")
    body = _render_tickets(tmp_path, ["TCK-20261201-A"], files=["tools/a.py", "tools/b.py"])["body"]
    change = _section(body, "## Change")
    assert "(code: see the diff)" in change and "x = 1" not in change and "secret" not in change
    assert "tools/a.py" not in change and "tools/b.py" not in change
    assert "```" not in body


def test_t6_problem_falls_back_to_a_root_cause_section_and_change_ends_with_leaves_out(tmp_path):
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    _full_ticket(root, Approach="How it works.", **{"Out of Scope": "- Rewriting closed tickets. More words here.\n- An LLM summary\n- A checklist\n- Fourth item"})
    for folder in ("staging_artifacts", "stored_artifacts"):
        (tmp_path / "agent-working" / folder / "TCK-20261201-A").mkdir(parents=True)
    (tmp_path / "agent-working/staging_artifacts/TCK-20261201-A/investigation.md").write_text(
        "# Inv\n\n## Root Cause Analysis\nThe guard was missing.\n\n## Next\nunrelated\n", encoding="utf-8")
    body = _render_tickets(tmp_path, ["TCK-20261201-A"])["body"]
    assert _section(body, "## Problem").strip() == "The guard was missing."
    change = _section(body, "## Change").strip().splitlines()
    assert change == ["How it works.", "Leaves out: Rewriting closed tickets; An LLM summary; A checklist"]
    # stored_artifacts wins when both exist
    (tmp_path / "agent-working/stored_artifacts/TCK-20261201-A/investigation.md").write_text(
        "## Root cause\nStored text.\n", encoding="utf-8")
    assert _section(_render_tickets(tmp_path, ["TCK-20261201-A"])["body"], "## Problem").strip() == "Stored text."


def test_t6b_a_root_cause_heading_stops_at_the_next_heading_of_the_same_or_higher_level(tmp_path):
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    _full_ticket(root)
    inv = tmp_path / "agent-working/stored_artifacts/TCK-20261201-A"
    inv.mkdir(parents=True)
    (inv / "investigation.md").write_text(
        "## Findings\nintro\n### Root cause\nThe real cause.\n#### Detail\nkept\n### Other\nNOT THIS\n## Next\nNOR THIS\n", encoding="utf-8")
    problem = _section(_render_tickets(tmp_path, ["TCK-20261201-A"])["body"], "## Problem")
    assert "The real cause." in problem and "kept" in problem and "NOT THIS" not in problem and "NOR THIS" not in problem


def _render_from_relative_root(tmp_path, monkeypatch, ids):
    """Render as production does: cwd is the repo root and the tickets root is the relative `agent-working/tickets`, so a
    ticket's Record path is repo-relative and does not grow with pytest's basetemp (TCK-20261207-PR-RENDER-T7-FAILS-ON-A-LONG-TMP-PATH)."""
    registry = REAL_LAYER_REGISTRY.resolve()
    monkeypatch.chdir(tmp_path)
    runner = FakeRunner([
        _git_log_rule([f"{i}: x" for i in ids]),
        _git_diff_rule([f"agent-working/tickets/{i}.md" for i in ids]),
    ])
    return pr_render.render(tickets_root=Path(TICKETS), layer_registry_path=registry, run_command=runner)


def test_t7_verification_has_one_result_one_record_and_gaps_only_when_present(tmp_path, monkeypatch):
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    _write_ticket(root, "TCK-20261201-A", "ai", "Thing",
                  test_summary="ran stuff\nResult: 12 passed\nlog at agent-working/x/run.out and more\nKnown gap: net untested")
    body = _render_from_relative_root(tmp_path, monkeypatch, ["TCK-20261201-A"])["body"]
    ver = _section(body, "## Verification").strip().splitlines()
    assert ver[0] == "- Result: 12 passed"
    assert ver[1].startswith("- Record: ") and "agent-working/x/run.out" in ver[1]
    assert ver[2] == "- Known gap: net untested"
    assert pr_render.KNOWN_GAPS_NONE_STATED not in body
    clean = _write_ticket(root, "TCK-20261202-B", "ai", "Other", test_summary="12 passed.\n- Revert evidence: 3 tests FAIL")
    body2 = _render_from_relative_root(tmp_path, monkeypatch, ["TCK-20261202-B"])["body"]
    assert _gap_lines(body2) == [] and pr_render.KNOWN_GAPS_NONE_STATED in body2  # the revert-evidence skip still applies
    assert "- Result: 12 passed." in body2


def test_t7_record_path_is_repo_relative_and_costs_one_line_whatever_the_tmp_path_length(tmp_path, monkeypatch):
    deep = tmp_path / ("d" * 120)  # longer than the basetemp that made the absolute-root form overflow
    root = deep / TICKETS
    root.mkdir(parents=True)
    _write_ticket(root, "TCK-20261201-A", "ai", "Thing", test_summary="Result: 12 passed\nKnown gap: net untested")
    body = _render_from_relative_root(deep, monkeypatch, ["TCK-20261201-A"])["body"]
    record = next(ln for ln in _section(body, "## Verification").splitlines() if ln.startswith("- Record: "))
    assert record == "- Record: agent-working/tickets/TCK-20261201-A.md" and pr_render._line_cost(record) == 1
    assert _gap_lines(body) == ["- Known gap: net untested"]


def test_t8_several_tickets_render_one_tagged_block_each_with_the_cap_applied_per_block(tmp_path):
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    long = "\n".join(f"p{i}" for i in range(9))
    _full_ticket(root, "TCK-20261201-A", Problem=long)
    _full_ticket(root, "TCK-20261202-B", Problem="short")
    body = _render_tickets(tmp_path, ["TCK-20261201-A", "TCK-20261202-B"])["body"]
    problem = _section(body, "## Problem").strip().splitlines()
    assert problem[0] == "**TCK-20261201-A**: p0" and problem[3] == "p3" and problem[4].startswith("… (full text:")
    assert problem[5] == "**TCK-20261202-B**: short"
    behaviour = _section(body, "## Behaviour change")
    assert "**TCK-20261201-A**:" in behaviour and "**TCK-20261202-B**:" in behaviour


def test_t9_check_compares_section_by_section_and_an_old_layout_reports_differences_exit_0(tmp_path, capsys):
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    tickets_root, rendered, live_body = _rendered_and_hand_filled_live(tmp_path, rules)
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"], CommandResult(0, json.dumps({"title": rendered["title"], "body": live_body}), "")), *rules])
    assert pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)["matches"] is True
    old = "## What landed\nx\n\n## Tickets\n| a | b | c |\n\n## Why\ny\n\n## Verification\nz\n\n## Review notes\nn\n\nCloses: TCK-20260924-A\n"
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"], CommandResult(0, json.dumps({"title": rendered["title"], "body": old}), "")), *rules])
    result = pr_render.check_against_live(run_command=runner, tickets_root=tickets_root)
    assert result["matches"] is False and "## Summary" in result["differing_sections"]
    assert "## What landed" in result["unexpected_sections"]


def test_t9b_the_governing_section_is_a_generated_section_under_check(tmp_path):
    sections = pr_render.load_template()
    with_gov = pr_render.render_ticketless_body("t", "w", ["CLAUDE.md"], sections, [])
    without = pr_render.render_ticketless_body("t", "w", ["docs/x.md"], sections, [])
    assert "## Governing paths touched" in with_gov and "## Governing paths touched" not in without
    assert pr_render.compare_generated_body(with_gov, with_gov, sections)["differing_sections"] == []
    assert pr_render.compare_generated_body(without, with_gov, sections)["differing_sections"] == ["## Governing paths touched"]


def test_t13_the_1027_ticket_fits_every_cap_and_problem_names_movement_py(tmp_path):
    src = Path("agent-working/tickets/done/TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN.md")
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    tid = src.stem
    (root / src.name).write_text(src.read_text(encoding="utf-8") + (
        "\n## Problem\nA body killed in the actions phase still moves: `_killed_this_tick` is not checked in movement.py:120.\n"
        # four physical lines that count as five (the second is about 200 characters), so the cap of 4 has to cut the last
        "The move is applied after the kill, " + "and the same body is processed again in the same tick " * 3 + "before cleanup.\n"
        "It is then killed again.\nThe second kill is reported too.\n\n## Approach\nGuard movement on `_killed_this_tick`.\n\n## Revert Path\nRevert the guard in movement.py.\n"
    ), encoding="utf-8")
    body = _render_tickets(tmp_path, [tid])["body"]
    caps = {"## Summary": 2, "## Problem": 4, "## Change": 4, "## Behaviour change": 3, "## Verification": 3, "## Revert path": 2}
    for heading, cap in caps.items():
        skip = ("… (full text:", "- Known gap:") if heading == "## Verification" else ("… (full text:",)  # gaps render outside its cap
        lines = [l for l in _section(body, heading).strip().splitlines() if not l.startswith(skip)]
        assert sum(map(pr_render._line_cost, lines)) <= cap, (heading, lines)  # caps count 160-wide lines, not physical ones
    assert "movement.py" in _section(body, "## Problem")
    gaps = _gap_lines(body)  # TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP: the ticket's FAIL line shows
    assert len(gaps) == 1 and "FAIL" in gaps[0] and len(gaps[0]) <= pr_render.WRAP_WIDTH  # 397 characters in the ticket
    assert "1 failed" in gaps[0]  # the real failure; the ticket's only FAIL is inside a ticket id further on
    paragraphs = [l for l in body.splitlines() if len(l) > 40]
    assert len(paragraphs) == len(set(paragraphs))  # no paragraph repeats


def test_t14_a_ticketless_render_uses_the_template_headings_and_passes_the_lint(tmp_path):
    from tools.delivery import pr_body_lint
    (tmp_path / TICKETS).mkdir(parents=True)
    runner = FakeRunner([_git_log_rule([]), _git_diff_rule(["docs/a.md", "docs/b.md"])])
    body = pr_render.render(tickets_root=tmp_path / TICKETS, run_command=runner, theme="T", scope="ai", why="W")["body"]
    assert _section(body, "## Summary").strip() == "T" and _section(body, "## Problem").strip() == "W"
    assert "What landed" not in body and "## Why" not in body and "Changed files" not in body and "docs/a.md" not in body
    behaviour = _section(body, "## Behaviour change")
    assert f"{pr_body_lint.LIFECYCLE_LINE} {pr_render.NO_TICKET_NA}" in behaviour
    dated = body.replace("(none: this PR closes no ticket)", "| TCK-20261201-X | s | t |")  # inside the body's own ## Tickets
    assert dated != body and pr_body_lint.find_missing_lifecycle(dated) is None
    without = "\n".join(l for l in dated.splitlines() if not l.startswith(pr_body_lint.LIFECYCLE_LINE))
    assert pr_body_lint.find_missing_lifecycle(without) is not None


def test_the_spec_flag_is_gone_with_a_pointer(capsys):
    with pytest.raises(SystemExit):
        pr_render.main(["--spec", "x.json"])
    assert "--template" in capsys.readouterr().err


def test_c1_a_long_line_is_counted_as_wrapped_but_written_as_one_physical_line(tmp_path):
    long = "word " * 20 + "- 1 failed " + "word " * 40  # about 330 characters with a mid-line " - 1 failed"
    lines = pr_render.cap_lines(long, 4, "p")
    assert len(lines) == 1 and lines[0] == " ".join(long.split())
    assert pr_render._line_cost(lines[0]) == 2
    (tmp_path / TICKETS).mkdir(parents=True)
    _full_ticket(tmp_path / TICKETS, Problem=long + "\nsecond line")
    body = _render_tickets(tmp_path, ["TCK-20261201-A"])["body"]
    problem = _section(body, "## Problem").strip().splitlines()
    assert len(problem) == 2 and problem[0] == " ".join(long.split())  # 2 + 1 lines counted, 2 physical lines written
    for heading in ("## Problem", "## Change", "## Revert path"):
        assert not [l for l in _section(body, heading).splitlines() if l.startswith(("- ", "1. ", "| ", "> "))]


def test_c1_a_cap_that_falls_inside_a_line_shortens_that_line_and_adds_the_pointer():
    long = " ".join(f"w{i}" for i in range(200))  # well over 2 x 160 characters
    out = pr_render.cap_lines("first\n" + long + "\nlast", 3, "P")
    assert out[0] == "first" and out[1].endswith("\u2026") and pr_render._line_cost(out[1]) <= 2
    assert out[-1] == "\u2026 (full text: P)" and "last" not in out
    kept = pr_render.cap_lines("first\n" + long + "\nlast line", 3, "P", keep_tail=True)
    assert kept[0] == "first" and "last line" in kept and kept[-1] == "\u2026 (full text: P)"


def test_c2_a_long_lifecycle_section_still_leaves_room_for_src_and_the_ledger_ids(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    _full_ticket(tmp_path / TICKETS, extra="", **{
        "Durable state, lifecycle and clocks": "durable " * 120,
        "Files Changed": "- docs/parity_ledger/x.yaml: COMB-001 and COMB-002; docs/guidelines/intentional_divergences.md"})
    body = _render_tickets(tmp_path, ["TCK-20261201-A"], files=["src/a.py"])["body"]
    behaviour = _section(body, "## Behaviour change").strip().splitlines()
    assert len(behaviour) == 3 and "full text" not in " ".join(behaviour)
    assert behaviour[0].startswith("- Durable state, lifecycle and clocks:") and behaviour[0].endswith("\u2026")
    assert behaviour[1] == "- src: yes" and "COMB-001, COMB-002" in behaviour[2] and "divergence" in behaviour[2]


# ---------------------------------------------------------------------------
# TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP: gap lines render outside Verification's cap
# ---------------------------------------------------------------------------

_LONG_RESULT = "Result: " + "alpha " * 40 + "end of result"  # over 160 characters, counts as 2 lines
_HUGE_RESULT = "Result: " + "alpha " * 90 + "end of result"  # over 3 x 160 characters
_THREE_GAPS = "\nKnown gap: one.\nKnown gap: two.\nKnown gap: three."


def test_gaps_ac1_every_gap_renders_after_a_short_or_a_long_result(tmp_path):
    body = _render_with_summary(tmp_path / "a", test_summary="Result: ok" + _THREE_GAPS)
    assert _gap_lines(body) == ["- Known gap: one.", "- Known gap: two.", "- Known gap: three."]
    body = _render_with_summary(tmp_path / "b", test_summary=_LONG_RESULT + "\nKnown gap: after a long result.")
    assert _gap_lines(body) == ["- Known gap: after a long result."]
    assert pr_render.KNOWN_GAPS_NONE_STATED not in body


def test_gaps_ac2_a_fail_cut_from_the_result_shows_in_a_gap_line_and_a_fully_visible_one_is_not_repeated(tmp_path):
    result = "Result: " + "alpha " * 90 + "then 1 FAIL in lane z " + "omega " * 10
    body = _render_with_summary(tmp_path / "a", test_summary=result)
    rendered_result = _section(body, "## Verification").splitlines()[0]
    assert "FAIL" not in rendered_result
    gaps = _gap_lines(body)
    assert len(gaps) == 1 and "FAIL" in gaps[0] and len(gaps[0]) <= 160 and gaps[0].startswith("- Known gap: \u2026")
    body = _render_with_summary(tmp_path / "b", test_summary="Result: 3 passed, 1 FAIL in lane z")
    assert _gap_lines(body) == [] and pr_render.KNOWN_GAPS_NONE_STATED not in body
    # equality, not substring: "2 FAIL" is inside "12 FAIL" and must still show
    body = _render_with_summary(tmp_path / "c", test_summary="Result: 12 FAIL\n2 FAIL")
    assert _gap_lines(body) == ["- Known gap: 2 FAIL"]


def test_gaps_ac2_a_long_gap_line_keeps_its_late_fail_with_an_ellipsis_at_each_cut_end(tmp_path):
    line = "word " * 41 + "FAIL " + "tail " * 38  # about 400 characters, FAIL past character 200
    gaps = _gap_lines(_render_with_summary(tmp_path, test_summary="Result: ok\n" + line))
    assert len(gaps) == 1 and "FAIL" in gaps[0] and len(gaps[0]) <= 160
    assert gaps[0].startswith("- Known gap: \u2026") and gaps[0].endswith("\u2026")
    after = "word " * 45 + "FAIL 2 of 26 cells " + "tail " * 38  # what follows the FAIL stays in the centred window
    kept = _gap_lines(_render_with_summary(tmp_path / "after", test_summary="Result: ok\n" + after))
    assert "FAIL 2 of 26 cells" in kept[0] and len(kept[0]) <= 160
    zero = "lead " * 20 + "0 failed " + "mid " * 20 + "1 failed here " + "x " * 30 + "FAILS " + "tail " * 40
    shifted = _gap_lines(_render_with_summary(tmp_path / "count", test_summary="Result: ok\n" + zero))
    assert shifted[0].startswith("- Known gap: \u20261 failed here") and "FAILS" in shifted[0] and len(shifted[0]) <= 160
    in_id = "see TCK-1-TESTS-FAIL-ONLY " + "word " * 45 + "then FAIL 2 of 26 " + "tail " * 38  # the anchor skips the id
    anchored = _gap_lines(_render_with_summary(tmp_path / "id", test_summary="Result: ok\n" + in_id))
    assert "FAIL 2 of 26" in anchored[0] and "TCK-1" not in anchored[0] and len(anchored[0]) <= 160
    ends = _gap_lines(_render_with_summary(tmp_path / "end", test_summary="Result: ok\n" + "word " * 60 + "FAIL"))
    assert ends[0].endswith("FAIL") and len(ends[0]) <= 160


def test_gaps_ac3_a_completion_summary_gap_renders_and_a_repeated_gap_renders_once(tmp_path):
    body = _render_with_summary(tmp_path, test_summary="Result: ok\nKnown gap: both places.",
                                completion_summary="Done.\n- Known gap: both places.\n- Known gap: only here.")
    assert _gap_lines(body) == ["- Known gap: both places.", "- Known gap: only here."]


def test_gaps_ac4_an_unbroken_gap_is_cut_by_characters(tmp_path):
    for i, gap in enumerate(["x" * 300, "ab " + "y" * 300]):
        gaps = _gap_lines(_render_with_summary(tmp_path / str(i), test_summary="Result: ok\nKnown gap: " + gap))
        assert len(gaps) == 1 and len(gaps[0]) == 160 and gaps[0].endswith("\u2026")
        assert gaps[0].count(gap[-1]) > 100  # never reduced to the ellipsis, or to the first short word


def test_gaps_ac5_a_result_over_the_cap_keeps_the_record_line_and_the_pointer(tmp_path):
    ver = _section(_render_with_summary(tmp_path, test_summary=_HUGE_RESULT), "## Verification").strip().splitlines()
    assert ver[0].startswith("- Result: alpha") and ver[0].endswith("\u2026")
    assert ver[1].startswith("- Record: ") and ver[2].startswith("\u2026 (full text: ")


def test_gaps_ac6_each_tickets_gaps_render_in_its_own_block(tmp_path):
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    _write_ticket(root, "TCK-20261201-A", "ai", "A", test_summary=_LONG_RESULT + "\nKnown gap: of A.")
    _write_ticket(root, "TCK-20261202-B", "ai", "B", test_summary="Result: ok\nKnown gap: of B.")
    ver = _section(_render_tickets(tmp_path, ["TCK-20261201-A", "TCK-20261202-B"])["body"], "## Verification").splitlines()
    a, b = ver.index("**TCK-20261201-A**:"), ver.index("**TCK-20261202-B**:")
    assert "- Known gap: of A." in ver[a:b] and "- Known gap: of B." in ver[b:] and "- Known gap: of A." not in ver[b:]
    assert pr_render.KNOWN_GAPS_NONE_STATED not in "\n".join(ver)
    _write_ticket(root, "TCK-20261202-B", "ai", "B", test_summary="Result: ok")
    body = _render_tickets(tmp_path, ["TCK-20261201-A", "TCK-20261202-B"])["body"]
    assert pr_render.KNOWN_GAPS_NONE_STATED not in body  # one ticket with a gap is enough


def test_gaps_ac8_check_reports_no_difference_on_a_fresh_body_with_gaps(tmp_path):
    root = tmp_path / TICKETS
    root.mkdir(parents=True)
    _write_ticket(root, "TCK-20260924-A", "ai", "Thing", test_summary=_LONG_RESULT + _THREE_GAPS)
    rules = [_git_log_rule(["TCK-20260924-A: x"]), _git_diff_rule(["agent-working/tickets/TCK-20260924-A.md"])]
    rendered = pr_render.render(tickets_root=root, run_command=FakeRunner(rules))
    assert len(_gap_lines(rendered["body"])) == 3
    runner = FakeRunner([
        (lambda cmd: cmd[:2] == ["gh", "pr"],
         CommandResult(0, json.dumps({"title": rendered["title"], "body": rendered["body"]}), "")), *rules])
    result = pr_render.check_against_live(run_command=runner, tickets_root=root)
    assert result["matches"] is True and result["differing_sections"] == []


# ---------------------------------------------------------------------------
# TCK-20261130-PR-BODY-SHOWS-ONE-TEST-SUMMARY-LINE-WITH-NO-SIGN-OF-MORE
# ---------------------------------------------------------------------------

_LONG_COMMENT = "<!--\n" + "\n".join(f"hidden {i}" for i in range(9)) + "\n-->"


def _one_ticket_body(tmp_path, **sections):
    (tmp_path / TICKETS).mkdir(parents=True)
    _full_ticket(tmp_path / TICKETS, **sections)
    return _render_tickets(tmp_path, ["TCK-20261201-A"])["body"]


def test_more_ac1_a_long_line_start_comment_is_never_cut_open(tmp_path):
    body = _one_ticket_body(tmp_path, Problem=_LONG_COMMENT + "\nThe real problem.", Approach="Guard it.\n  <!-- note\nover lines -->")
    before_review = body.split("## Review notes")[0]
    assert "<!--" not in before_review and "hidden" not in body
    assert _section(body, "## Problem").strip() == "The real problem." and _section(body, "## Change").strip() == "Guard it."
    for heading in ("## Behaviour change", "## Verification", "## Revert path", "## Tickets", "## Review notes"):
        assert heading in body


def test_more_ac1_an_unterminated_line_start_comment_loses_only_its_marker(tmp_path):
    body = _one_ticket_body(tmp_path, Approach="Guard it.\n  <!-- unterminated\nkept a\nkept b", **{"Out of Scope": "- a thing"})
    change = _section(body, "## Change").strip().splitlines()
    assert change[:4] == ["Guard it.", "unterminated", "kept a", "Leaves out: a thing"] and len(change) == 5
    assert change[-1].startswith("\u2026 (full text:")  # five lines over the cap of 4: cut with the pointer, no text lost to the marker
    assert "<!--" not in body.split("## Review notes")[0] and "## Revert path" in body


def test_more_ac1_a_mid_line_comment_stays_and_a_fenced_one_gives_only_the_placeholder(tmp_path):
    body = _one_ticket_body(tmp_path, Problem="Prose with <!-- inline --> text.", Approach="```\n<!-- in a fence\n```\nAfter.")
    assert _section(body, "## Problem").strip() == "Prose with <!-- inline --> text."
    assert _section(body, "## Change").strip() == "(code: see the diff)\nAfter."


def test_more_ac1_a_comment_in_the_test_or_completion_summary_is_not_shown_as_the_section(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    _write_ticket(tmp_path / TICKETS, "TCK-20261201-A", "ai", "Thing", test_summary="<!--\nnote\n\nmore\n-->\nResult: ok",
                  completion_summary="<!--\nnote\n\nmore\n-->\nDone.")
    body = _render_tickets(tmp_path, ["TCK-20261201-A"])["body"]
    assert _section(body, "## Summary").strip() == "Done." and _section(body, "## Verification").splitlines()[0] == "- Result: ok"
    assert "<!--" not in body.split("## Review notes")[0]


def test_more_ac2_a_comment_only_field_counts_as_missing(tmp_path):
    only = "<!-- placeholder\n  over two lines -->\n<!-- and another --> <!-- on one line -->"
    body = _one_ticket_body(tmp_path / "a", Problem=only, Approach=only, **{"Revert Path": only})
    for heading in ("## Problem", "## Change", "## Revert path"):
        assert _section(body, heading).strip() == "(none recorded)"
    inv = tmp_path / "b" / STORED_ARTIFACTS / "TCK-20261201-A"
    inv.mkdir(parents=True)
    (inv / "investigation.md").write_text("## Root cause\nFrom the investigation.\n", encoding="utf-8")
    body = _one_ticket_body(tmp_path / "b", Problem=only)
    assert _section(body, "## Problem").strip() == "From the investigation."


def test_more_ac2_a_comment_only_summary_result_and_lifecycle_are_never_shown(tmp_path):
    (tmp_path / TICKETS).mkdir(parents=True)
    path = _write_ticket(tmp_path / TICKETS, "TCK-20261201-A", "ai", "The title", test_summary="<!-- Result: 9 passed -->\nResult: 3 passed",
                         completion_summary="<!-- filled during Finalize -->")
    path.write_text(path.read_text(encoding="utf-8") + "\n## Durable state, lifecycle and clocks\n<!-- answer\nhere -->\n", encoding="utf-8")
    body = _render_tickets(tmp_path, ["TCK-20261201-A"], files=["src/a.py"])["body"]
    assert _section(body, "## Summary").strip() == "The title"
    assert _section(body, "## Verification").splitlines()[0] == "- Result: 3 passed"
    assert pr_render.NOT_RECORDED in _section(body, "## Behaviour change")


def _gap_summary_body(tmp_path, summary, completion="Done."):
    return _section(_render_with_summary(tmp_path, test_summary=summary, completion_summary=completion), "## Verification").strip().splitlines()


def _pointers(lines):
    return [i for i, line in enumerate(lines) if line.startswith("\u2026 (full text: ") and line.endswith("## Test Summary)")]


def test_more_ac3_a_multi_line_summary_with_no_result_line_gets_one_pointer_before_the_gaps(tmp_path):
    ver = _gap_summary_body(tmp_path / "a", "ran the suite\n2 failed later\nKnown gap: net untested.")
    assert ver[0] == "- Result: ran the suite" and ver[1].startswith("- Record: ")
    assert _pointers(ver) == [2] and ver[3] == "- Known gap: net untested."
    long_first = "word " * 120 + "\nsecond line"
    ver = _gap_summary_body(tmp_path / "b", long_first)
    assert len(_pointers(ver)) == 1 and ver[1].startswith("- Record: ") and _pointers(ver) == [2]


def test_more_ac3_no_pointer_with_a_result_line_or_a_one_line_summary(tmp_path):
    for i, summary in enumerate(["intro\nResult: 3 passed\nmore detail", "- Result: 3 passed\nmore", "3 passed.", "3 passed.\n<!-- note -->"]):
        assert _pointers(_gap_summary_body(tmp_path / str(i), summary)) == [], summary


def test_more_ac3c_a_later_failure_count_beside_a_result_line_gets_one_pointer(tmp_path):
    ver = _gap_summary_body(tmp_path / "a", "Result: 3 passed\nlater lane: 2 failed\nand again: 1 failed")
    assert ver[0] == "- Result: 3 passed" and _pointers(ver) == [2]
    quiet = ["Result: 3 passed\n0 failed elsewhere", "Result: 3 passed\nKnown gap: 2 failed in lane z",
             "Result: 3 passed\n2 failed, see FAIL log", "Result: 3 passed\n- Revert evidence: 2 failed without the fix",
             "Result: 1 failed, 3 passed\nnothing else"]
    for i, summary in enumerate(quiet):
        assert _pointers(_gap_summary_body(tmp_path / str(i), summary)) == [], summary


def test_more_ac3a_a_bare_result_line_with_counts_below_gets_the_pointer(tmp_path):
    ver = _gap_summary_body(tmp_path, "Result:\n- 12 passed\n- 1 failed")
    assert ver[0] == "- Result:" and ver[1].startswith("- Record: ") and _pointers(ver) == [2]
    # the line shown is the FIRST `Result:` line: a later valued one does not stand in for it
    ver = _gap_summary_body(tmp_path / "later", "Result:\nResult: 3 passed")
    assert ver[0] == "- Result:" and _pointers(ver) == [2]


def test_more_ac3b_an_empty_result_line_does_not_hide_an_empty_known_gap(tmp_path):
    ver = _gap_summary_body(tmp_path, "Result:\nKnown gap:")
    assert "- Known gap:" in ver and pr_render.KNOWN_GAPS_NONE_STATED not in ver


def test_more_ac4_a_long_approach_with_no_out_of_scope_is_cut_with_the_pointer_last(tmp_path):
    approach = "\n".join(f"step {i}" for i in range(9))
    change = _section(_one_ticket_body(tmp_path / "a", Approach=approach), "## Change").strip().splitlines()
    assert change[:4] == ["step 0", "step 1", "step 2", "step 3"] and change[4].startswith("\u2026 (full text:") and len(change) == 5
    change = _section(_one_ticket_body(tmp_path / "b", Approach=approach, **{"Out of Scope": "- a thing"}), "## Change").strip().splitlines()
    assert change[:4] == ["step 0", "step 1", "step 2", "Leaves out: a thing"] and change[4].startswith("\u2026 (full text:")


@pytest.mark.parametrize("text, expected", [
    ("# Investigation: the root cause of X\n\n## Background\nwhole file\n", "(none recorded)"),
    ("## Root cause\nAt level two.\n", "At level two."),
    ("### The root cause\nAt level three.\n", "At level three."),
])
def test_more_ac5_the_root_cause_heading_needs_level_two_or_deeper(tmp_path, text, expected):
    inv = tmp_path / STORED_ARTIFACTS / "TCK-20261201-A"
    inv.mkdir(parents=True)
    (inv / "investigation.md").write_text(text, encoding="utf-8")
    assert _section(_one_ticket_body(tmp_path), "## Problem").strip() == expected


# ---------------------------------------------------------------------------
# TCK-20261220-PR-RENDER-FILED-TICKETS-SECTION: `## Filed tickets` lists what the branch adds under todos/ or inprogress/
# ---------------------------------------------------------------------------

def _filed_ticket(root: Path, folder: str, ticket_id: str, summary: str = "Found on #1 by a seat. Second sentence.",
                  status: str = "OPEN", with_summary: bool = True):
    directory = root / TICKETS / folder
    directory.mkdir(parents=True, exist_ok=True)
    section = f"## Request Summary\n{summary}\n\n" if with_summary else ""
    (directory / f"{ticket_id}.md").write_text(
        f"---\nstatus: active\nlayer: ai\nticket_id: {ticket_id}\n---\n\n# {ticket_id}\n\n## Title\nFiled {ticket_id}\n\n"
        f"## Status\n{status}\n\n## Tier\nhotfix\n\n{section}## Test Summary\nx\n",
        encoding="utf-8",
    )
    return f"{posix(TICKETS)}/{folder}/{ticket_id}.md"


def _filed_runner(added, closing_id="TCK-20261220-CLOSER"):
    def diff_rule(cmd):
        return cmd[:2] == ["git", "diff"]

    def diff_result(cmd):
        if "--diff-filter=A" in cmd:
            return CommandResult(0, "\n".join(added) + "\n", "")
        return CommandResult(0, f"{posix(TICKETS)}/done/{closing_id}.md\n", "")

    class Runner(FakeRunner):
        def __call__(self, cmd, timeout=30):
            if diff_rule(cmd):
                self.calls.append(cmd)
                return diff_result(cmd)
            return super().__call__(cmd, timeout)

    return Runner([_git_log_rule([f"{closing_id}: close"])])


def _render_filed(tmp_path, added, **filed):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    _write_ticket(tickets_root / "done", "TCK-20261220-CLOSER", "ai", "Closer")
    paths = [_filed_ticket(tmp_path, *spec) if isinstance(spec, tuple) else spec for spec in added]
    return pr_render.render(tickets_root=tickets_root, run_command=_filed_runner(paths))


def test_two_filed_tickets_render_rows_with_id_title_why_status(tmp_path):
    result = _render_filed(tmp_path, [
        ("todos", "TCK-20261220-FILED-ONE"),
        ("todos/seat-communication", "TCK-20261220-FILED-TWO", "Why two. More text.", "PARKED"),
    ])
    section = _section(result["body"], "## Filed tickets")
    assert "| TCK-20261220-FILED-ONE | Filed TCK-20261220-FILED-ONE | Found on #1 by a seat. | OPEN (todos) |" in section
    assert "| TCK-20261220-FILED-TWO | Filed TCK-20261220-FILED-TWO | Why two. | PARKED (todos/seat-communication) |" in section
    assert result["body"].index("## Tickets") < result["body"].index("## Filed tickets") < result["body"].index("## Review notes")


def test_a_branch_that_files_nothing_has_no_filed_section(tmp_path):
    assert "## Filed tickets" not in _render_filed(tmp_path, [])["body"]


def test_a_modified_ticket_is_not_filed(tmp_path):
    # `--diff-filter=A` lists only additions, so a modified todos/ ticket never reaches the section
    _filed_ticket(tmp_path, "todos", "TCK-20261220-ONLY-EDITED")
    assert "## Filed tickets" not in _render_filed(tmp_path, [])["body"]


def test_a_ticket_moved_to_done_is_not_listed_as_filed(tmp_path):
    done_path = f"{posix(TICKETS)}/done/TCK-20261220-CLOSER.md"
    assert "## Filed tickets" not in _render_filed(tmp_path, [done_path])["body"]


def test_a_filed_ticket_without_request_summary_says_none_recorded_and_does_not_fail(tmp_path):
    result = _render_filed(tmp_path, [("todos", "TCK-20261220-NO-WHY", "", "OPEN", False)])
    assert "| TCK-20261220-NO-WHY | Filed TCK-20261220-NO-WHY | (none recorded) | OPEN (todos) |" in result["body"]


def test_a_filed_inprogress_ticket_is_listed_with_its_folder(tmp_path):
    result = _render_filed(tmp_path, [("inprogress", "TCK-20261220-STARTED", "Why. x", "INPROGRESS")])
    assert "INPROGRESS (inprogress)" in _section(result["body"], "## Filed tickets")


def test_a_missing_filed_file_renders_none_recorded_cells(tmp_path):
    result = _render_filed(tmp_path, [f"{posix(TICKETS)}/todos/TCK-20261220-GONE.md"])
    assert "| TCK-20261220-GONE | (none recorded) | (none recorded) | (todos) |" in result["body"]


def test_the_filed_section_says_when_the_branchs_own_diff_was_unreadable(tmp_path):
    path = _filed_ticket(tmp_path, "todos", "TCK-20261220-FILED-ONE")
    unreadable = pr_render.render_filed_tickets([path], tmp_path, diff_ok=False)
    assert unreadable.startswith(pr_render.FILED_UNREADABLE) and "TCK-20261220-FILED-ONE" in unreadable
    assert pr_render.FILED_UNREADABLE not in pr_render.render_filed_tickets([path], tmp_path)
    assert pr_render.render_filed_tickets([], tmp_path, diff_ok=False) == ""  # nothing filed: no section


def test_a_failed_merge_base_diff_reaches_the_filed_section_of_both_body_kinds(tmp_path):
    tickets_root = tmp_path / TICKETS
    (tickets_root / "done").mkdir(parents=True)
    _write_ticket(tickets_root / "done", "TCK-20261220-CLOSER", "ai", "Closer")
    path = _filed_ticket(tmp_path, "todos", "TCK-20261220-FILED-ONE")

    def render(subjects, **options):
        normal = _filed_runner([path])

        def run(cmd, timeout=30):
            if cmd[:2] == ["git", "diff"] and any("..." in part for part in cmd):
                return CommandResult(128, "", "fatal: no merge base")
            if cmd[:2] == ["git", "log"]:
                return CommandResult(0, subjects, "")
            return normal(cmd, timeout)

        return _section(pr_render.render(tickets_root=tickets_root, run_command=run, **options)["body"], "## Filed tickets")

    assert pr_render.FILED_UNREADABLE in render("TCK-20261220-CLOSER: close\n")
    ticketless = render("file a ticket\n", theme="File a ticket", scope="ai", why="Found in review.")
    assert pr_render.FILED_UNREADABLE in ticketless


def test_a_body_with_the_filed_section_passes_the_lint(tmp_path):
    from tools.delivery import pr_body_lint
    body = _render_filed(tmp_path, [("todos", "TCK-20261220-FILED-ONE")])["body"]
    assert "## Filed tickets" in body
    assert pr_body_lint.main(environ={"PR_BODY": body}) == 0


# --- TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND ---------------------------

_TODOS, _DONE = f"{TICKETS}/todos", f"{TICKETS}/done"


def _git(repo, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo, check=True, capture_output=True)


def _discovered(repo):
    """(changed ticket ids, filed ticket paths, changed files) of the checked-out branch against main."""
    run = _git_runner(repo)
    return (pr_render.discover_changed_ticket_ids(run, "main"), pr_render.discover_filed_ticket_paths(run, "main"),
            pr_render.discover_changed_files(run, "main"))


@pytest.fixture
def repo_with_two_open_tickets(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, f"{_TODOS}/TCK-20260101-CLOSED-BY-MAIN.md", "open\n", "init")
    _commit(repo, f"{_TODOS}/TCK-20260102-EDITED-BY-MAIN.md", "open\n", "init")
    _git(repo, "checkout", "-q", "-b", "feature")
    return repo


def test_a_branch_behind_main_does_not_report_the_tickets_main_changed(repo_with_two_open_tickets):
    repo = repo_with_two_open_tickets
    filed = f"{_TODOS}/TCK-20260103-FILED-BY-BRANCH.md"
    _commit(repo, filed, "new\n", "branch files a ticket")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "rm", "-q", f"{_TODOS}/TCK-20260101-CLOSED-BY-MAIN.md")
    _commit(repo, f"{_DONE}/TCK-20260101-CLOSED-BY-MAIN.md", "closed, with a long summary\n", "main closes")
    _commit(repo, f"{_TODOS}/TCK-20260102-EDITED-BY-MAIN.md", "edited\n", "main edits")
    _commit(repo, f"{_TODOS}/TCK-20260104-FILED-BY-MAIN.md", "new\n", "main files")
    _git(repo, "checkout", "-q", "feature")

    assert _discovered(repo) == (["TCK-20260103-FILED-BY-BRANCH"], [filed], [filed])


def test_files_that_already_landed_by_squash_merge_are_not_reported(repo_with_two_open_tickets):
    repo = repo_with_two_open_tickets
    _commit(repo, f"{_TODOS}/TCK-20260103-LANDED.md", "new\n", "branch files the first ticket")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "--squash", "feature")
    _git(repo, "commit", "-q", "-m", "squash merge")
    _git(repo, "checkout", "-q", "feature")
    later = f"{_TODOS}/TCK-20260104-LATER.md"
    _commit(repo, later, "new\n", "branch files the second ticket")

    assert _discovered(repo) == (["TCK-20260104-LATER"], [later], [later])


def test_a_ticket_the_branch_closes_is_changed_but_not_filed(repo_with_two_open_tickets):
    repo = repo_with_two_open_tickets
    ticket = "TCK-20260101-CLOSED-BY-MAIN"
    _git(repo, "rm", "-q", f"{_TODOS}/{ticket}.md")
    _commit(repo, f"{_DONE}/{ticket}.md", "closed, with a long summary\n", "branch closes")

    ids, filed, files = _discovered(repo)
    assert (ids, filed) == ([ticket], [])
    assert files == [f"{_DONE}/{ticket}.md", f"{_TODOS}/{ticket}.md"]


@pytest.mark.parametrize(("failing", "reported"), [("main..HEAD", False), ("main...HEAD", True)])
def test_a_failed_git_diff_reports_nothing_unless_only_the_merge_base_is_missing(failing, reported):
    path = f"{_TODOS}/TCK-20260101-X.md"

    def run(cmd, timeout=30):
        return CommandResult(128, "", "fatal") if cmd[-1] == failing else CommandResult(0, path + "\n", "")

    paths = [path] if reported else []
    assert pr_render.discover_changed_ticket_ids(run, "main") == (["TCK-20260101-X"] if reported else [])
    assert pr_render.discover_filed_ticket_paths(run, "main") == paths
    assert pr_render.discover_changed_files(run, "main") == paths
