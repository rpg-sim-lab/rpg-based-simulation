"""Report-only post-close check (TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB). T-numbers follow the ticket's test_plan.md.

Every tree is a tmp_path; git and the GitHub API are faked. Nothing here reads the real checkout's tickets or shards.
"""
from __future__ import annotations

import csv
import json
import os
import re
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from tools.agent_working_paths import (
    AGENT_MONITORING,
    STAGING_ARTIFACTS,
    STORED_ARTIFACTS,
    TICKETS,
)
from tools.gate_checks import post_close_check as pcc
from tools.gate_checks.post_close_check import Context, Job, Line

REPO = Path(__file__).resolve().parents[2]
HEADER = ("timestamp", "ticket_id", "title", "status", "summary", "artifacts_path")

WORKFLOW = """
on: {pull_request: null}
jobs:
  changed-files:
    runs-on: x
    steps: [{run: echo}]
  resync-gate:
    runs-on: x
    steps: [{run: echo}]
  tools-a-e:
    runs-on: x
    steps:
      - run: |
          pytest tests/tools tests/codebase
  tools-f-z:
    runs-on: x
    steps:
      - run: |
          pytest tests/tools
  unit-infra:
    name: Unit · infra / observability
    needs: [resync-gate]
    if: ${{ !cancelled() && (needs.resync-gate.result != 'success' || needs.resync-gate.outputs.pr_content_unchanged != 'true') }}
    runs-on: x
    steps:
      - run: |
          pytest tests/unit/api tests/unit/cli
  perf-cert-arena:
    needs: [changed-files, resync-gate]
    if: ${{ needs.resync-gate.outputs.pr_content_unchanged != 'true' && needs.changed-files.outputs.run_perf_cert_arena == 'true' }}
    runs-on: x
    steps:
      - run: |
          pytest tests/arena
  scenario-lane:
    needs: [changed-files, resync-gate]
    if: ${{ needs.changed-files.outputs.run_scenario_lane == 'true' }}
    runs-on: x
    steps:
      - run: |
          pytest tests/mechanic_scenarios
  agent-orchestration:
    needs: [resync-gate]
    if: ${{ needs.resync-gate.outputs.pr_content_unchanged != 'true' }}
    runs-on: x
    steps:
      - run: |
          pytest tests/agent_orchestration
  simq-grade-drift:
    if: github.ref == 'refs/heads/main' || github.event_name == 'schedule'
    runs-on: x
    steps: [{run: echo}]
  code-health-sarif:
    if: ${{ github.event_name == 'pull_request' }}
    runs-on: x
    steps: [{run: echo}]
"""
LANES = ["tools-a-e", "tools-f-z", "unit-infra", "perf-cert-arena", "scenario-lane", "agent-orchestration",
         "simq-grade-drift", "code-health-sarif"]


def ok_needs(**override: str) -> dict:
    needs = {n: {"result": "success", "outputs": {}} for n in LANES}
    needs["changed-files"] = {"result": "success", "outputs": {"run_perf_cert_arena": "false", "run_scenario_lane": "false"}}
    needs["resync-gate"] = {"result": "success", "outputs": {"pr_content_unchanged": "false"}}
    for name in ("perf-cert-arena", "scenario-lane"):
        needs[name]["result"] = "skipped"
    needs["simq-grade-drift"]["result"] = "skipped"
    for name, result in override.items():
        needs[name.replace("_", "-")]["result"] = result
    return needs


def ticket_text(tid: str, tier: str = "standard", extra: str = "", test_summary: str = "", files_changed: str = "",
                done: bool = True) -> str:
    status, phase = ("historical", "done") if done else ("active", "open")
    return (f"---\nstatus: {status}\nlayer: ai\nauthority: P1\naudience: agent\nticket_id: {tid}\nphase: {phase}\n"
            f"date: 2026-07-05\ntags: []\n---\n\n# {tid}\n\n## Title\nFixture\n\n## Status\nDONE\n\n## Tier\n{tier}\n\n"
            f"## Priority\nP2\n\n## Test Summary\n{test_summary}\n\n## Files Changed\n{files_changed}\n{extra}")


def artifact(tid: str, kind: str, body: str = "Some content.") -> str:
    return (f"---\nstatus: historical\nlayer: ai\nauthority: P2\naudience: agent\nticket_id: {tid}\n"
            f"artifact_type: {kind}\ntags: []\n---\n\n# {kind}\n\n{body}\n")


def make_tree(root: Path, tid: str = "TCK-A", tier: str = "standard", *, log_rows: int = 1, artifacts: bool = True,
              docs_section: str = "None.", **ticket_kw: str) -> Path:
    """A closed ticket with its artifacts and one working_log row: every condition passes."""
    done = root / TICKETS / "done"
    done.mkdir(parents=True, exist_ok=True)
    (done / f"{tid}.md").write_text(ticket_text(tid, tier, **ticket_kw), encoding="utf-8")
    log = root / TICKETS / "working_log.csv"
    new = not log.exists()
    with log.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        for _ in range(log_rows):
            w.writerow(["2026-07-05T00:00:00Z", tid, "Fixture", "DONE", "x", ""])
    if artifacts and tier == "standard":
        stored = root / STORED_ARTIFACTS / tid
        stored.mkdir(parents=True, exist_ok=True)
        for name, kind in (("plan.md", "plan"), ("test_plan.md", "test_plan")):
            (stored / name).write_text(artifact(tid, kind), encoding="utf-8")
        (stored / "investigation.md").write_text(
            artifact(tid, "investigation", f"## Docs Requiring Update\n{docs_section}\n"), encoding="utf-8")
    (root / AGENT_MONITORING / "data").mkdir(parents=True, exist_ok=True)
    return root


_DEFAULT = object()


def ctx(root: Path, changed: list[str], *, needs: object = _DEFAULT, base_done: set[str] | None = None,
        api=None, event: str = "pull_request", workflow: str | None = WORKFLOW) -> Context:
    return Context(root=root, event=event, changed=changed, base_done=set() if base_done is None else base_done,
                   needs=ok_needs() if needs is _DEFAULT else needs, workflow_text=workflow, head_sha="abc123",
                   head_ref="feature", pr_number=7, repo="o/r", api=api)


def by_label(lines: list[Line]) -> dict[str, Line]:
    return {ln.label: ln for ln in lines}


def write_events(root: Path, rows: list[dict], kind: str = "events") -> None:
    week = root / AGENT_MONITORING / "data" / "2026-W49"
    week.mkdir(parents=True, exist_ok=True)
    with (week / f"{kind}.jsonl").open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


# --------------------------------------------------------------------------- T1 conditions


def test_t1_every_condition_passes_on_a_clean_close(tmp_path: Path) -> None:
    make_tree(tmp_path)
    lines = by_label(pcc.build(ctx(tmp_path, [])))
    for label in ("1 finalized and frontmatter", "2 artifacts migrated", "3 working_log row", "4 tier and priority",
                  "5 docs declared were updated", "8 gate verdicts resolved", "5 changed docs are declared"):
        assert lines[label].state == pcc.PASS, (label, lines[label])
    assert lines["6 closure record"].state == pcc.MISSING


@pytest.mark.parametrize("defect,label", [
    ("inprogress_copy", "1 finalized and frontmatter"),
    ("bad_frontmatter", "1 finalized and frontmatter"),
    ("no_artifacts", "2 artifacts migrated"),
    ("staging_left", "2 artifacts migrated"),
    ("two_rows", "3 working_log row"),
    ("no_row", "3 working_log row"),
    ("bad_priority", "4 tier and priority"),
    ("doc_not_changed", "5 docs declared were updated"),
])
def test_t1_each_condition_flags_its_defect(tmp_path: Path, defect: str, label: str) -> None:
    tid = "TCK-A"
    make_tree(tmp_path, log_rows={"two_rows": 2, "no_row": 0}.get(defect, 1), artifacts=defect != "no_artifacts",
              docs_section="- `docs/guides/x.md`: why" if defect == "doc_not_changed" else "None.")
    done = tmp_path / TICKETS / "done" / f"{tid}.md"
    if defect == "inprogress_copy":
        (tmp_path / TICKETS / "inprogress").mkdir(parents=True)
        (tmp_path / TICKETS / "inprogress" / f"{tid}.md").write_text(ticket_text(tid, done=False), encoding="utf-8")
    if defect == "bad_frontmatter":
        done.write_text(done.read_text().replace("status: historical", "status: active"), encoding="utf-8")
    if defect == "staging_left":
        (tmp_path / STAGING_ARTIFACTS / tid).mkdir(parents=True)
    if defect == "bad_priority":
        done.write_text(done.read_text().replace("## Priority\nP2", "## Priority\nurgent"), encoding="utf-8")
    assert by_label(pcc.build(ctx(tmp_path, [])))[label].state == pcc.FLAG


def test_t1_reverse_docs_flags_an_undeclared_doc_and_ignores_registry(tmp_path: Path) -> None:
    make_tree(tmp_path, files_changed="- `docs/guides/a.md`")
    lines = by_label(pcc.build(ctx(tmp_path, ["docs/guides/a.md", "docs/REGISTRY.yaml"])))
    assert lines["5 changed docs are declared"].state == pcc.PASS
    lines = by_label(pcc.build(ctx(tmp_path, ["docs/guides/a.md", "docs/guides/b.md"])))
    assert lines["5 changed docs are declared"].state == pcc.FLAG
    assert "docs/guides/b.md" in lines["5 changed docs are declared"].detail


# --------------------------------------------------------------------------- TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES

REVERSE = "5 changed docs are declared"
FORWARD = "5 docs declared were updated"
GEN_SRC = 'from pathlib import Path\n_REPO_ROOT = Path(".")\n_DEFAULT_OUTPUT = _REPO_ROOT / "docs" / "brainstorm" / "x_view.md"\n'
FOLDED = ("- docs/plans/infra/: sub/plan.md, a.md, and in epics/: b.md, c.md\n"
          "- docs/guides/: `g.md`")


def _reverse(root: Path, changed: list[str]) -> Line:
    return by_label(pcc.build(ctx(root, changed)))[REVERSE]


def _write(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


def test_rule_a_a_doc_a_tools_generator_names_as_its_output_is_accepted(tmp_path: Path) -> None:
    """Rule a a doc a tools generator names as its output is accepted."""
    make_tree(tmp_path)
    _write(tmp_path, "tools/gen/make_view.py", GEN_SRC)
    assert _reverse(tmp_path, ["docs/brainstorm/x_view.md"]).state == pcc.PASS
    other = _reverse(tmp_path, ["docs/brainstorm/x_view.md", "docs/brainstorm/other.md"])
    assert other.state == pcc.FLAG and "docs/brainstorm/other.md" in other.detail and "x_view" not in other.detail


def test_rule_a_the_list_is_derived_so_a_new_generator_needs_no_code_change(tmp_path: Path) -> None:
    """Rule a the list is derived so a new generator needs no code change."""
    make_tree(tmp_path)
    assert pcc.generated_docs(tmp_path) == set()
    _write(tmp_path, "tools/gen/one.py", GEN_SRC)
    _write(tmp_path, "tools/gen/two.py", GEN_SRC.replace("x_view.md", "y_view.md").replace("_DEFAULT_OUTPUT", "_COMBINED_OUTPUT_PATH"))
    _write(tmp_path, "tools/gen/regen.py", '"""python3 tools/gen/regen.py --format md > docs/performance/inv.md"""\n')
    _write(tmp_path, "tools/gen/not_output.py", '_REPO_ROOT = 1\n_NAME = _REPO_ROOT / "docs" / "z.md"\n_OUTPUT_DIR = "docs/z.md"\n')
    _write(tmp_path, "tools/gen/broken.py", "def (:\n")
    assert pcc.generated_docs(tmp_path) == {"docs/brainstorm/x_view.md", "docs/brainstorm/y_view.md", "docs/performance/inv.md"}


def test_rule_a_real_tree_every_docs_output_constant_under_tools_is_in_the_derived_list() -> None:
    """Rule a real tree every docs output constant under tools is in the derived list."""
    found = set()
    for path in (REPO / "tools").rglob("*.py"):
        for m in re.finditer(r'^_?[A-Z_]*OUTPUT[A-Z_]*\s*=\s*_REPO_ROOT\s*/\s*"docs"((?:\s*/\s*"[^"]+")+)', path.read_text(encoding="utf-8"), re.M):
            found.add("docs" + "".join("/" + part for part in re.findall(r'"([^"]+)"', m.group(1))))
    assert len(found) >= 7
    assert found <= pcc.generated_docs(REPO)
    assert "docs/performance/phase_inventory.md" in pcc.generated_docs(REPO)


def test_rule_b_a_doc_named_by_another_ticket_file_changed_in_the_pr_is_accepted(tmp_path: Path) -> None:
    """Rule b a doc named by another ticket file changed in the pr is accepted."""
    make_tree(tmp_path, files_changed="- `docs/guides/a.md`")
    ride = f"{TICKETS.as_posix()}/todos/TCK-RIDE.md"
    _write(tmp_path, ride, ticket_text("TCK-RIDE", files_changed="- `docs/guides/b.md`"))
    assert _reverse(tmp_path, ["docs/guides/a.md", "docs/guides/b.md", ride]).state == pcc.PASS
    assert _reverse(tmp_path, ["docs/guides/a.md", "docs/guides/b.md"]).state == pcc.FLAG  # ticket file not in this PR


def test_rule_b_only_the_two_sections_count_and_a_deleted_ticket_declares_nothing(tmp_path: Path) -> None:
    """Rule b only the two sections count and a deleted ticket declares nothing."""
    make_tree(tmp_path, files_changed="- `docs/guides/a.md`")
    ride = f"{TICKETS.as_posix()}/todos/TCK-RIDE.md"
    _write(tmp_path, ride, ticket_text("TCK-RIDE", files_changed="- nothing", extra="\n## Request Summary\nSee docs/guides/b.md\n"))
    gone = f"{TICKETS.as_posix()}/todos/TCK-GONE.md"  # in the changed list, absent at head
    result = _reverse(tmp_path, ["docs/guides/a.md", "docs/guides/b.md", ride, gone])
    assert result.state == pcc.FLAG and "docs/guides/b.md" in result.detail


def test_rule_c_folded_form_declares_names_under_the_directory_prefix(tmp_path: Path) -> None:
    """Rule c folded form declares names under the directory prefix."""
    assert pcc.folded_docs(FOLDED) == {
        "docs/plans/infra/sub/plan.md", "docs/plans/infra/a.md",
        "docs/plans/infra/epics/b.md", "docs/plans/infra/epics/c.md", "docs/guides/g.md"}
    make_tree(tmp_path, files_changed=FOLDED)
    changed = ["docs/plans/infra/sub/plan.md", "docs/plans/infra/epics/c.md", "docs/guides/g.md"]
    assert _reverse(tmp_path, changed).state == pcc.PASS
    missing = _reverse(tmp_path, changed + ["docs/plans/infra/d.md"])
    assert missing.state == pcc.FLAG and "docs/plans/infra/d.md" in missing.detail


@pytest.mark.parametrize("line", [
    "docs/plans/infra/: a.md",  # no list marker is fine, so this one DOES count; see the assertion below
    "- some prose: docs/plans/infra/: a.md",
    "- docs/plans/infra: a.md",
    "- docs/plans/infra/ a.md, b.md",
    "- docs/plans/infra/: see the note.md",
    "- docs/plans/infra/: a.md and b.md",
    "- a.md, b.md",
])
def test_rule_c_strictness_negative_cases(line: str) -> None:
    """Rule c strictness negative cases."""
    got = pcc.folded_docs(line)
    if line.startswith("docs/plans/infra/: a.md"):
        assert got == {"docs/plans/infra/a.md"}
    else:
        assert got == set()


def test_rule_c_a_folded_line_outside_files_changed_and_related_docs_declares_nothing(tmp_path: Path) -> None:
    """Rule c a folded line outside files changed and related docs declares nothing."""
    make_tree(tmp_path, files_changed="- nothing", extra=f"\n## Implementation Notes\n{FOLDED}\n")
    result = _reverse(tmp_path, ["docs/guides/g.md"])
    assert result.state == pcc.FLAG
    make_tree(tmp_path, tid="TCK-C", files_changed="- nothing", extra=f"\n## Related Docs\n{FOLDED}\n")
    assert _reverse(tmp_path, ["docs/guides/g.md"]).state == pcc.PASS


V2_1015 = ("src: core/service_refusals.py (new); data/content/strategy/blocker_settings.yaml. docs: "
           "mechanics/04_strategic_cognition.md, mechanics/content_usage_matrix.md, guidelines/intentional_divergences.md "
           "(2.227), parity_ledger/strategic_cognition.yaml (STRAT-358), REGISTRY.yaml. tests: the four above plus x/y.md")
V2_1052 = (
    "- **docs and registries:** docs/mechanics/01_entity_anatomy.md §5, 02_combat_laws.md §4, "
    "attribute_progression_contract.md; docs/guidelines/intentional_divergences.md\n"
    "  2.260 and 2.261; docs/parity_ledger/progression.yaml (PROG-064 rewritten, notes on 065/066/087, new PROG-139) "
    "and social_narrative.yaml (SOC-253);\n"
    "  docs/engine/known_limitations.md (dirty-audit line); docs/performance/phase_inventory.json; "
    "registries/mechanisms.yaml (`evolution`);")
V2_1026 = (
    "- docs: engine/deterministic_execution.md, engine/kernel.md, engine/known_limitations.md; "
    "architecture/performance_optimization_decisions.md, distributed_workers_adr.md, next_generation_engine_adr.md; "
    "four files in plans/architecture; parity_ledger combat_movement, infrastructure, social_narrative, "
    "strategic_cognition; guidelines/intentional_divergences.md; performance/benchmark_identity_schema.md, "
    "hash_callsite_inventory.md and .json; simulation_quality/event_type_coverage.md; "
    "testing/requirement_traceability.md; REGISTRY.yaml")
V2_995 = (
    "- docs/: guidelines/intentional_divergences.md (2.218, 2.222-2.224 incl. the Measured lines), mechanics/03 and 04, "
    "parity_ledger (strategic_cognition STRAT-290..292, town_resource), core/update_intents.md, "
    "world_rules/life-body/survival-needs.md, REGISTRY.yaml.")
V2_1020 = ("data/content/perception/perception_settings.yaml; docs (known_limitations, intentional_divergences 2.229, "
           "ch04, content_usage_matrix, perception.md, parity STRAT-360); tests (test_perception_calibration)")
V2_1057 = ("- docs/plans/agent_infrastructure/: github_delivery_process/plan.md, plans_tracking.md, "
           "and in ai_first_hardening_epics/: standalone_items.md")


def _v2(text: str) -> set[str]:
    return pcc.docs_context_docs(text)


def test_v2_1015_a_docs_context_mid_line_declares_its_four_docs_and_stops_at_tests() -> None:
    """V2 1015 a docs context mid line declares its four docs and stops at tests."""
    got = _v2(V2_1015)
    assert {"docs/mechanics/04_strategic_cognition.md", "docs/mechanics/content_usage_matrix.md",
            "docs/guidelines/intentional_divergences.md", "docs/parity_ledger/strategic_cognition.yaml"} <= got
    assert not any(x.endswith("blocker_settings.yaml") or x.endswith("y.md") or "service_refusals" in x for x in got)


def test_v2_1052_declares_its_eight_named_paths_over_the_continuation_lines() -> None:
    """V2 1052 declares its eight named paths over the continuation lines."""
    assert _v2(V2_1052) == {
        "docs/mechanics/01_entity_anatomy.md", "docs/mechanics/02_combat_laws.md",
        "docs/mechanics/attribute_progression_contract.md", "docs/guidelines/intentional_divergences.md",
        "docs/parity_ledger/progression.yaml", "docs/parity_ledger/social_narrative.yaml",
        "docs/engine/known_limitations.md", "docs/performance/phase_inventory.json"}


def test_v2_1026_declares_every_path_with_an_extension_and_nothing_else() -> None:
    """V2 1026 declares every path with an extension and nothing else."""
    got = _v2(V2_1026)
    assert got >= {
        "docs/engine/deterministic_execution.md", "docs/engine/kernel.md", "docs/engine/known_limitations.md",
        "docs/architecture/performance_optimization_decisions.md", "docs/architecture/distributed_workers_adr.md",
        "docs/architecture/next_generation_engine_adr.md", "docs/guidelines/intentional_divergences.md",
        "docs/performance/benchmark_identity_schema.md", "docs/performance/hash_callsite_inventory.md",
        "docs/simulation_quality/event_type_coverage.md", "docs/testing/requirement_traceability.md"}
    assert not [x for x in got if "parity_ledger" in x or "plans/architecture" in x or x.endswith(".json")]


def test_v2_995_declares_the_named_paths_and_not_the_shorthand() -> None:
    """V2 995 declares the named paths and not the shorthand."""
    got = _v2(V2_995)
    assert {"docs/guidelines/intentional_divergences.md", "docs/core/update_intents.md",
            "docs/world_rules/life-body/survival-needs.md"} <= got
    assert not [x for x in got if "mechanics" in x or "parity_ledger" in x]


def test_v2_1020_the_extensionless_shorthand_line_declares_nothing() -> None:
    """V2 1020 the extensionless shorthand line declares nothing."""
    assert _v2(V2_1020) == set()


def test_v2_leaves_v1_alone_and_adds_nothing_for_a_v1_line() -> None:
    """V2 leaves v1 alone and adds nothing for a v1 line."""
    assert pcc.folded_docs(V2_1057)
    assert not any("ai_first_hardening_epics" in x for x in _v2(V2_1057))


def test_v2_negatives_bare_name_without_directory_extensionless_and_parenthesised_declare_nothing() -> None:
    """V2 negatives bare name without directory extensionless and parenthesised declare nothing."""
    assert _v2("docs: a.md, b.yaml") == set()  # bare names, no current directory
    assert _v2("- docs: guides/parity_ledger, mechanics/ch04") == set()  # no extension
    assert _v2("- docs/guides/g.md (see also docs/guides/hidden.md, other.md)") == {"docs/guides/g.md"}  # parens
    assert _v2("docs: guides/a.md. tests: tests/x.md, guides/b.md") == {"docs/guides/a.md"}  # stops at `. tests:`
    assert _v2("- see x.md and y.yaml") == set()  # prose, no docs token, no directory
    assert _v2("docs: guides/a.md; b.md") == {"docs/guides/a.md"}  # a group ends at `;`, so b.md has no directory


def test_v2_only_files_changed_and_related_docs_count_through_the_check(tmp_path: Path) -> None:
    """V2 only files changed and related docs count through the check."""
    make_tree(tmp_path, files_changed="- nothing", extra=f"\n## Implementation Notes\n{V2_1015}\n")
    assert _reverse(tmp_path, ["docs/mechanics/content_usage_matrix.md"]).state == pcc.FLAG
    make_tree(tmp_path, tid="TCK-C", files_changed=V2_1015)
    assert _reverse(tmp_path, ["docs/mechanics/content_usage_matrix.md"]).state == pcc.PASS


def test_forward_a_valid_disposition_closure_is_na_and_an_invalid_one_flags(tmp_path: Path) -> None:
    """Forward a valid disposition closure is na and an invalid one flags."""
    make_tree(tmp_path, artifacts=False, extra=DISPOSITION)
    lines = [ln for ln in pcc.build(ctx(tmp_path, [])) if ln.section == "ticket TCK-A"]
    assert by_label(lines)[FORWARD].state == "NA (disposition)"
    bad = "\n## Disposition\nNOT-A-VALUE\n\n## Disposition Rationale\nsee 791e6bf6b\n"
    make_tree(tmp_path / "bad", artifacts=False, extra=bad)
    lines = [ln for ln in pcc.build(ctx(tmp_path / "bad", [])) if ln.section == "ticket TCK-A"]
    assert by_label(lines)[FORWARD].state == pcc.FLAG
    make_tree(tmp_path / "plain", artifacts=False)  # a standard ticket with no investigation.md still flags
    lines = [ln for ln in pcc.build(ctx(tmp_path / "plain", [])) if ln.section == "ticket TCK-A"]
    assert by_label(lines)[FORWARD].state == pcc.FLAG


def test_header_has_no_owner_practice_no_bare_m1_and_the_v4_sentence() -> None:
    """Header has no owner practice no bare m1 and the v4 sentence."""
    assert "owner practice" not in pcc.HEADER and not re.search(r"\bM1\b", pcc.HEADER)
    assert "not required by branch protection" in pcc.HEADER and "6889318166" in pcc.HEADER
    assert pcc.HEADER.startswith("Report-only: nothing here fails the PR. ")
    assert pcc.HEADER.endswith("This code and its path list come from the PR itself (§28a residual).")
    assert "It is not required by branch protection: the SDLC merge rule that would make checks " in pcc.HEADER


# --------------------------------------------------------------------------- T2 which tickets a PR closes


def test_t2_closed_ticket_rule(tmp_path: Path) -> None:
    done = tmp_path / TICKETS / "done"
    (done / "epic-folder").mkdir(parents=True)
    for name in ("TCK-NEW.md", "TCK-EDITED.md", "SEQUENCE.md", "epic-folder/TCK-CHILD.md", "epic-folder/TCK-MOVED.md"):
        (done / name).write_text("x", encoding="utf-8")
    head = pcc.done_ticket_files(tmp_path)
    assert "SEQUENCE" not in head
    # TCK-EDITED and TCK-MOVED were under done/ at base (MOVED was flat: a flat-to-folder move is not a closure)
    assert pcc.closed_tickets(head, {"TCK-EDITED.md", "TCK-MOVED.md"}) == ["TCK-CHILD", "TCK-NEW"]


def test_t2_no_closing_ticket_still_reports_pr_lines(tmp_path: Path) -> None:
    (tmp_path / TICKETS / "done").mkdir(parents=True)
    lines = pcc.build(ctx(tmp_path, ["tools/x.py"], base_done=set()))
    labels = by_label(lines)
    assert labels["closing tickets"].detail == "no ticket closed"
    assert labels["OD-12 other open PR closes the same ticket"].state == "NA (no ticket closed)"
    assert any(ln.section == "layer 2" for ln in lines)


# --------------------------------------------------------------------------- T3 disposition and epic


DISPOSITION = "\n## Disposition\nSTALE-PREMISE\n\n## Disposition Rationale\nPremise false since 791e6bf6b.\n"


@pytest.mark.parametrize("extra,changed,second,expected", [
    ("\n## Disposition\nNOT-A-VALUE\n\n## Disposition Rationale\nsee 791e6bf6b\n", [], False, pcc.FLAG),
    (DISPOSITION, ["docs/x.md"], False, "NA (disposition)"),
    (DISPOSITION, ["src/core/a.py"], True, "unknown (disposition ticket in a mixed PR that changes src/)"),
    (DISPOSITION, ["src/core/a.py"], False, pcc.FLAG),
])
def test_t3_disposition_is_judged_here_and_migration_check_is_not_called(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, extra: str, changed: list[str], second: bool, expected: str) -> None:
    make_tree(tmp_path, artifacts=False, extra=extra)
    if second:
        make_tree(tmp_path, tid="TCK-B")
    calls = []
    monkeypatch.setattr(pcc.dcs, "check_migration_complete", lambda *a, **k: calls.append(a) or ("PASS", ""))
    lines = [ln for ln in pcc.build(ctx(tmp_path, changed)) if ln.section == "ticket TCK-A"]
    assert by_label(lines)["2 artifacts migrated"].state == expected
    assert all(c[0] != "TCK-A" for c in calls)


def test_t3_epic_is_na_for_migration_and_floors(tmp_path: Path) -> None:
    make_tree(tmp_path, tier="epic")
    lines = pcc.build(ctx(tmp_path, ["tools/x.py"]))
    assert by_label(lines)["2 artifacts migrated"].state == "NA (epic)"
    assert any(ln.state == "NA (epic)" and ln.section.startswith("floor (CI") for ln in lines)
    assert any(ln.state == "NA (epic)" and ln.section.startswith("floor (closer") for ln in lines)


# --------------------------------------------------------------------------- T5, T6 floor from CI lanes


def test_t5_split_tools_lanes_must_both_pass(tmp_path: Path) -> None:
    jobs = pcc.parse_jobs(WORKFLOW)
    good = pcc.floor_from_lanes(ctx(tmp_path, []), jobs, ["tests/tools/"])["tests/tools/"]
    assert good.state == "ran, passed" and "tools-a-e" in good.detail and "tools-f-z" in good.detail
    bad = pcc.floor_from_lanes(ctx(tmp_path, [], needs=ok_needs(tools_f_z="failure")), jobs, ["tests/tools/"])
    assert bad["tests/tools/"].state == pcc.FLAG and "tools-f-z failure" in bad["tests/tools/"].detail


def test_t5_partial_not_in_any_lane_and_unmapped_src(tmp_path: Path) -> None:
    jobs = pcc.parse_jobs(WORKFLOW)
    floor = pcc.floor_from_lanes(ctx(tmp_path, []), jobs, ["tests/unit/", "tests/nowhere/"])
    assert floor["tests/unit/"].state == "partial"
    assert floor["tests/nowhere/"].state == pcc.FLAG and floor["tests/nowhere/"].detail == "not in any PR lane"
    dirs, unmapped = pcc.expected_dirs(["src/ai/x.py", "tools/y.py", "docs/z.md"])
    assert dirs == ["tests/tools/"] and unmapped == ["src/ai/x.py"]


def fake_api(routes: dict[str, "tuple[int, object]"], calls: list[str] | None = None):
    def api(path: str) -> "tuple[int, object]":
        if calls is not None:
            calls.append(path)
        for prefix, answer in routes.items():
            if path.startswith(prefix):
                return answer
        return 404, None
    return api


def resync_needs() -> dict:
    needs = ok_needs(unit_infra="skipped")
    needs["resync-gate"]["outputs"]["pr_content_unchanged"] = "true"
    return needs


RUNS = "/repos/o/r/actions/workflows/test.yml/runs"
WALK_UNKNOWN = "unknown (unchanged re-sync; no earlier run in the last 10 passed or failed this lane)"


@pytest.mark.parametrize("api_name,conclusion,expected", [
    ("Unit · infra / observability", "success", "skipped (unchanged re-sync; passed on prev12345)"),
    ("Unit · infra / observability (3.12)", "success", "skipped (unchanged re-sync; passed on prev12345)"),
    ("Unit · infra / observability", "failure", pcc.FLAG),
    (None, None, WALK_UNKNOWN),
    # the Actions API never reports the job id; a row carrying only the id is not this lane
    ("unit-infra", "success", WALK_UNKNOWN),
])
def test_t6_resync_walk_matches_the_display_name(tmp_path: Path, api_name: str | None, conclusion: str | None,
                                                 expected: str) -> None:
    jobs = [{"name": api_name, "conclusion": conclusion}] if api_name else []
    api = fake_api({RUNS: (200, {"workflow_runs": [{"id": 1, "head_sha": "abc123"}, {"id": 2, "head_sha": "prev123456789"}]}),
                    "/repos/o/r/actions/runs/2/jobs": (200, {"jobs": jobs})})
    c = ctx(tmp_path, [], needs=resync_needs(), api=api)
    job = {j.name: j for j in pcc.parse_jobs(WORKFLOW)}
    assert pcc.lane_state(c, job["unit-infra"], job)[0] == expected


DISPLAY = "Unit · infra / observability"


@pytest.mark.parametrize("legs,expected", [
    (("success", "success"), "skipped (unchanged re-sync; passed on prev12345)"),
    (("success", "failure"), pcc.FLAG),
    (("success", "cancelled"), WALK_UNKNOWN),
])
def test_t6_a_matrix_job_passed_only_if_every_leg_did(tmp_path: Path, legs: tuple[str, str], expected: str) -> None:
    jobs = [{"name": f"{DISPLAY} ({i})", "conclusion": c} for i, c in enumerate(legs)]
    api = fake_api({RUNS: (200, {"workflow_runs": [{"id": 2, "head_sha": "prev123456789"}]}),
                    "/repos/o/r/actions/runs/2/jobs": (200, {"jobs": jobs})})
    job = {j.name: j for j in pcc.parse_jobs(WORKFLOW)}
    assert pcc.lane_state(ctx(tmp_path, [], needs=resync_needs(), api=api), job["unit-infra"], job)[0] == expected


@pytest.mark.parametrize("earlier", ["skipped", "cancelled"])
def test_t6_d1_the_walk_steps_over_a_skipped_or_cancelled_run_to_an_older_success(tmp_path: Path, earlier: str) -> None:
    runs = [{"id": 1, "head_sha": "abc123"}, {"id": 2, "head_sha": "newer0000"}, {"id": 3, "head_sha": "older1234567"}]
    api = fake_api({RUNS: (200, {"workflow_runs": runs}),
                    "/repos/o/r/actions/runs/2/jobs": (200, {"jobs": [{"name": DISPLAY, "conclusion": earlier}]}),
                    "/repos/o/r/actions/runs/3/jobs": (200, {"jobs": [{"name": DISPLAY, "conclusion": "success"}]})})
    job = {j.name: j for j in pcc.parse_jobs(WORKFLOW)}
    state = pcc.lane_state(ctx(tmp_path, [], needs=resync_needs(), api=api), job["unit-infra"], job)
    assert state == ("skipped (unchanged re-sync; passed on older1234)", "", True)


def test_t6_d1_ten_skipped_runs_give_unknown_not_a_flag(tmp_path: Path) -> None:
    runs = [{"id": i, "head_sha": f"sha{i:06d}"} for i in range(1, 11)]
    routes = {RUNS: (200, {"workflow_runs": runs})}
    routes.update({f"/repos/o/r/actions/runs/{i}/jobs": (200, {"jobs": [{"name": DISPLAY, "conclusion": "skipped"}]})
                   for i in range(1, 11)})
    job = {j.name: j for j in pcc.parse_jobs(WORKFLOW)}
    state = pcc.lane_state(ctx(tmp_path, [], needs=resync_needs(), api=fake_api(routes)), job["unit-infra"], job)
    assert state == (WALK_UNKNOWN, "", False)


def test_t6_d2_a_path_unaffected_lane_on_a_resync_is_a_path_skip_with_no_api_call(tmp_path: Path) -> None:
    needs = resync_needs()  # pr_content_unchanged true; perf-cert-arena skipped and run_perf_cert_arena false
    calls: list[str] = []
    job = {j.name: j for j in pcc.parse_jobs(WORKFLOW)}
    state = pcc.lane_state(ctx(tmp_path, [], needs=needs, api=fake_api({}, calls)), job["perf-cert-arena"], job)
    assert state == ("skipped (no affected path)", "", True)
    assert calls == []


def test_t6_path_skip_scenario_by_its_own_result_and_unexplained(tmp_path: Path) -> None:
    job = {j.name: j for j in pcc.parse_jobs(WORKFLOW)}
    c = ctx(tmp_path, [])
    assert pcc.lane_state(c, job["perf-cert-arena"], job)[0] == "skipped (no affected path)"
    needs = ok_needs()
    needs["changed-files"]["outputs"].update(run_perf_cert_arena="true", run_scenario_lane="true")
    needs["perf-cert-arena"]["result"] = "success"
    # The perf job passing says nothing about the scenarios: each result is the scenario job's own.
    state = pcc.lane_state(ctx(tmp_path, [], needs=needs), job["scenario-lane"], job)
    assert state == (pcc.FLAG, "skipped, unexplained", False)
    for result, expected in (("success", "ran, passed"), ("failure", pcc.FLAG)):
        needs["scenario-lane"]["result"] = result
        assert pcc.lane_state(ctx(tmp_path, [], needs=needs), job["scenario-lane"], job)[0] == expected
    needs = ok_needs(tools_a_e="skipped")
    assert pcc.lane_state(ctx(tmp_path, [], needs=needs), job["tools-a-e"], job)[:2] == (pcc.FLAG, "skipped, unexplained")
    assert pcc.lane_state(c, job["simq-grade-drift"], job)[0] == "skipped (not run on pull_request)"


def test_t6_one_cancelled_lane_is_that_lanes_flag_and_api_reads_still_happen(tmp_path: Path) -> None:
    make_tree(tmp_path)
    calls: list[str] = []
    api = fake_api({"/repos/o/r/pulls?": (200, [])}, calls)
    lines = pcc.build(ctx(tmp_path, ["tools/x.py"], needs=ok_needs(tools_a_e="cancelled"), api=api))
    assert by_label(lines)["tools-a-e"].state == pcc.FLAG
    assert any(c.startswith("/repos/o/r/pulls?") for c in calls)


# --------------------------------------------------------------------------- T7 architecture line


def arch_lines(root: Path, changed: list[str] = ["src/core/a.py"]) -> list[Line]:  # noqa: B006
    return [ln for ln in pcc.build(ctx(root, changed)) if ln.section == "architecture verdict"]


def test_t7_recorded_n_of_m_never_a_bare_recorded(tmp_path: Path) -> None:
    make_tree(tmp_path)
    make_tree(tmp_path, tid="TCK-B")
    write_events(tmp_path, [{"run_id": "TCK-A", "phase": "Architecture-Verify", "agent": "architecture-reviewer",
                             "status": "ok"}])
    lines = arch_lines(tmp_path)
    assert lines[0].state == "recorded 1 of 2 closing tickets"
    assert by_label(lines)["TCK-A"].state == pcc.RECORDED and by_label(lines)["TCK-B"].state == pcc.MISSING
    assert "PR comment is not read" in lines[0].detail


def test_t7_gate_row_counts_and_runs_map_run_ids(tmp_path: Path) -> None:
    make_tree(tmp_path)
    make_tree(tmp_path, tid="TCK-B")
    write_events(tmp_path, [{"run_id": "run-9", "ticket_id": "TCK-B"}], kind="runs")
    write_events(tmp_path, [{"run_id": "run-9", "phase": "Architecture-Verify", "agent": "architecture-reviewer",
                             "status": "failed"}])
    write_events(tmp_path, [{"gate_verdict_id": "gv-1", "ticket_id": "TCK-A", "gate_id": "Architecture-Verify:verdict",
                             "verdict": "NEEDS_CHANGES", "blocking": False}], kind="gate_verdicts")
    lines = arch_lines(tmp_path)
    assert lines[0].state == "recorded 2 of 2 closing tickets"
    assert "gate NEEDS_CHANGES" in by_label(lines)["TCK-A"].detail


def test_t7_self_recorded_and_skipped_rows_do_not_count(tmp_path: Path) -> None:
    make_tree(tmp_path)
    write_events(tmp_path, [
        {"run_id": "TCK-A", "phase": "Architecture-Verify", "agent": "claude", "status": "ok"},
        {"run_id": "TCK-A", "phase": "Architecture-Verify", "agent": "self-review", "status": "ok"},
        {"run_id": "TCK-A", "phase": "Architecture-Verify", "agent": "architecture-reviewer", "status": "skipped"},
    ])
    lines = arch_lines(tmp_path)
    assert lines[0].state == pcc.MISSING
    detail = by_label(lines)["TCK-A"].detail
    assert "self-recorded (not counted): claude ok, self-review ok" in detail and "skipped" not in detail


def test_t7_no_src_no_line_and_src_without_ticket_missing(tmp_path: Path) -> None:
    make_tree(tmp_path)
    assert arch_lines(tmp_path, ["tools/x.py"]) == []
    (tmp_path / TICKETS / "done" / "TCK-A.md").unlink()
    lines = arch_lines(tmp_path)
    assert lines[0].state == pcc.MISSING and "no closing ticket" in lines[0].detail


# --------------------------------------------------------------------------- T8 OD-12


def od12(root: Path, api) -> Line:
    make_tree(root)
    return by_label(pcc.build(ctx(root, [], api=api)))["OD-12 other open PR closes the same ticket"]


def test_t8_found_and_none_found(tmp_path: Path) -> None:
    done = f"{TICKETS.as_posix()}/done/TCK-A.md"
    pulls = (200, [{"number": 7}, {"number": 8}])
    found = od12(tmp_path, fake_api({"/repos/o/r/pulls?": pulls,
                                     "/repos/o/r/pulls/8/files": (200, [{"filename": done, "status": "added"}])}))
    assert found.state == pcc.FLAG and "#8 also closes TCK-A" in found.detail
    renamed_inside = [{"filename": done, "status": "renamed", "previous_filename": f"{TICKETS.as_posix()}/done/x/TCK-A.md"}]
    none = od12(tmp_path, fake_api({"/repos/o/r/pulls?": pulls, "/repos/o/r/pulls/8/files": (200, renamed_inside)}))
    assert none.state == "none found"


@pytest.mark.parametrize("routes,expected", [
    ({"/repos/o/r/pulls?": (500, None)}, "unknown (pulls API 500)"),
    ({"/repos/o/r/pulls?": (403, None)}, "unknown (pulls API 403)"),
    ({"/repos/o/r/pulls?": (200, [{"number": 8}]), "/repos/o/r/pulls/8/files": (429, None)},
     "unknown (files API 429 on #8)"),
    ({"/repos/o/r/pulls?": (200, [{"number": n} for n in range(100, 152)])}, "unknown (52 open PRs, over the cap of 50)"),
])
def test_t8_any_api_failure_is_unknown_never_none(tmp_path: Path, routes: dict, expected: str) -> None:
    assert od12(tmp_path, fake_api(routes)).state == expected


def test_t8_no_api_is_unknown(tmp_path: Path) -> None:
    assert od12(tmp_path, None).state == "unknown (no API access)"


# --------------------------------------------------------------------------- T9 gate ledger


def test_t9_only_closing_tickets_unresolved_rows_count(tmp_path: Path) -> None:
    make_tree(tmp_path)
    write_events(tmp_path, [
        {"gate_verdict_id": "gv-other", "ticket_id": "TCK-OTHER", "gate_id": "g", "verdict": "FAIL", "blocking": True},
        {"gate_verdict_id": "gv-a", "ticket_id": "TCK-A", "gate_id": "g", "verdict": "FAIL", "blocking": True},
    ], kind="gate_verdicts")
    line = by_label(pcc.build(ctx(tmp_path, [])))["8 gate verdicts resolved"]
    assert line.state == pcc.FLAG and "1 unresolved" in line.detail and "TCK-OTHER" not in line.detail
    # An outcome row in the shape gate_ledger.record_outcome writes (gate_ledger.py:234) resolves the closing ticket's
    # verdict, so the line is literally PASS. (Review F4: the earlier form keyed the row on "kind" and computed the
    # expectation with gate_ledger itself, so it passed whatever happened.)
    write_events(tmp_path, [OUTCOME_ROW], kind="gate_verdicts")
    assert by_label(pcc.build(ctx(tmp_path, [])))["8 gate verdicts resolved"].state == pcc.PASS


OUTCOME_ROW = {"ts": "2026-12-05T00:00:00Z", "row_kind": "outcome", "gate_verdict_id": "gv-a", "outcome": "overridden",
               "followup_verdict_id": None, "note": None}


# --------------------------------------------------------------------------- T10 unknown, never pass; exit codes


def test_t10_missing_inputs_read_unknown(tmp_path: Path) -> None:
    make_tree(tmp_path)
    lines = by_label(pcc.build(ctx(tmp_path, ["tools/x.py"], needs=None)))
    assert lines["NEEDS_JSON"].state == "unknown (missing or malformed)"
    assert lines["tools-a-e"].state == "unknown (no result)"
    lines = by_label(pcc.build(Context(root=tmp_path, event="pull_request", changed=None, base_done=None, needs={},
                                       workflow_text=None)))
    assert lines["test.yml"].state == "unknown (not readable)"
    assert lines["changed files"].state == "unknown (diff not readable)"


def test_t10_a_lane_missing_from_needs_is_unknown_against_the_parsed_job_list(tmp_path: Path) -> None:
    needs = ok_needs()
    del needs["unit-infra"]
    needs["not-a-job"] = {"result": "failure"}
    lines = [ln for ln in pcc.build(ctx(tmp_path, [], needs=needs)) if ln.section == "lanes"]
    assert by_label(lines)["unit-infra"].state == "unknown (no result)"
    assert [ln.label for ln in lines] == [j.name for j in pcc.parse_jobs(WORKFLOW)]
    assert "not-a-job" not in {ln.label for ln in lines}


def test_t10_a_failed_read_inside_a_condition_is_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    make_tree(tmp_path)

    def boom(*a, **k):
        raise OSError("disk")
    monkeypatch.setattr(pcc.dcs, "check_working_log_exactly_one_row", boom)
    assert by_label(pcc.build(ctx(tmp_path, [])))["3 working_log row"].state == "unknown (read failed: OSError)"


def test_t10_exit_zero_with_findings_and_nonzero_on_a_crash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    make_tree(tmp_path, log_rows=0)
    monkeypatch.setattr(pcc, "context_from_env", lambda root, env: ctx(tmp_path, []))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert pcc.main(["ci"]) == 0
    monkeypatch.setattr(pcc, "build", lambda c: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        pcc.main(["ci"])


# --------------------------------------------------------------------------- T11 untrusted text


def test_t11_ticket_text_cannot_become_a_workflow_command_or_break_the_table(tmp_path: Path) -> None:
    make_tree(tmp_path, docs_section="- `docs/a.md`: x")
    hostile = "::error::pwn | `x` <b>\n::set-output name=x::y"
    text = pcc.render([Line("s", hostile, pcc.FLAG, hostile)])
    for line in text.splitlines():
        assert not line.lstrip().startswith("::")
        if line.startswith("| ") and "pwn" in line:
            assert line.count("|") == 4 and "`" not in line and "::" not in line


# --------------------------------------------------------------------------- T12 workflow shape (the real test.yml)


def test_t12_parsed_jobs_cover_every_real_job_but_setup_and_gate() -> None:
    text = (REPO / pcc.WORKFLOW_REL).read_text(encoding="utf-8")
    names = {j.name for j in pcc.parse_jobs(text)}
    all_jobs = set(yaml.safe_load(text)["jobs"])
    assert names == all_jobs - pcc.SETUP_JOBS - {pcc.GATE_JOB}
    assert "tests/tools" in next(j for j in pcc.parse_jobs(text) if j.name == "tools-f-z").paths


def test_t12_a_synthetic_added_job_appears_as_unknown_until_it_has_a_result(tmp_path: Path) -> None:
    added = WORKFLOW + "  brand-new:\n    runs-on: x\n    steps: [{run: echo}]\n"
    lines = by_label([ln for ln in pcc.build(ctx(tmp_path, [], workflow=added)) if ln.section == "lanes"])
    assert lines["brand-new"].state == "unknown (no result)"


def _real_gate_job() -> dict:
    return yaml.safe_load((REPO / pcc.WORKFLOW_REL).read_text(encoding="utf-8"))["jobs"][pcc.GATE_JOB]


EXCLUDED_FROM_NEEDS: frozenset[str] = frozenset()  # the exclusion list: empty (plan section 3)


def test_t12_the_gate_job_needs_every_other_job_drift_test() -> None:
    jobs = yaml.safe_load((REPO / pcc.WORKFLOW_REL).read_text(encoding="utf-8"))["jobs"]
    assert set(_real_gate_job()["needs"]) | EXCLUDED_FROM_NEEDS == set(jobs) - {pcc.GATE_JOB}


def test_t12_the_drift_test_fails_on_a_synthetic_added_job() -> None:
    jobs = set(yaml.safe_load((REPO / pcc.WORKFLOW_REL).read_text(encoding="utf-8"))["jobs"]) | {"brand-new"}
    assert set(_real_gate_job()["needs"]) | EXCLUDED_FROM_NEEDS != jobs - {pcc.GATE_JOB}


def test_t12_only_always_and_a_cancel_step_before_checkout_and_install() -> None:
    job = _real_gate_job()
    assert job["if"] == "always()"
    steps = job["steps"]
    assert steps[0]["if"] == "cancelled()" and "run" in steps[0] and "uses" not in steps[0], (
        "plan section 3 [R4]: the cancel step comes first, before checkout and uv sync, so a superseded run ends in seconds")
    first_install = min(i for i, s in enumerate(steps) if "checkout" in str(s.get("uses", "")) or "uv sync" in str(s.get("run", "")))
    assert first_install > 0, "plan section 3 [R4]: no checkout or uv sync before the cancel step"
    for step in steps[1:]:
        assert "!cancelled()" in str(step.get("if", "")), step


def test_t12_no_expression_inside_run_and_exactly_three_read_permissions() -> None:
    job = _real_gate_job()
    for step in job["steps"]:
        assert "${{" not in str(step.get("run", "")), step
    assert job["permissions"] == {"contents": "read", "pull-requests": "read", "actions": "read"}


# --------------------------------------------------------------------------- T13 failed and skipped lanes still report


def test_t13_failed_and_skipped_lanes_are_reported_and_exit_is_zero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                   capsys: pytest.CaptureFixture) -> None:
    make_tree(tmp_path)
    needs = ok_needs(tools_a_e="failure", agent_orchestration="skipped", code_health_sarif="failure")
    monkeypatch.setattr(pcc, "context_from_env", lambda root, env: ctx(tmp_path, ["tools/x.py"], needs=needs))
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert pcc.main(["ci"]) == 0
    lines = by_label(pcc.build(ctx(tmp_path, ["tools/x.py"], needs=needs)))
    assert lines["tools-a-e"].state == pcc.FLAG
    assert lines["agent-orchestration"].state == pcc.FLAG and lines["agent-orchestration"].detail == "skipped, unexplained"
    assert lines["code-health-sarif"].state == "continue-on-error, result not meaningful (advisory)"
    assert "tools-a-e" in summary.read_text() and "tools-a-e" in capsys.readouterr().out


# --------------------------------------------------------------------------- T14 other events


def test_t14_non_pull_request_event_checks_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def no_read(*a, **k):
        raise AssertionError("nothing may be read on a non-PR event")
    monkeypatch.setattr(pcc, "done_ticket_files", no_read)
    lines = pcc.build(ctx(tmp_path, [], event="push"))
    assert [(ln.label, ln.state) for ln in lines] == [("event", "NA (nothing checked on push)")]


# --------------------------------------------------------------------------- T16 non-git tree, cwd restored


def test_t16_non_git_tree_never_calls_git_and_cwd_is_restored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tree = make_tree(tmp_path / "tree")
    trap = tmp_path / "bin"
    trap.mkdir()
    marker = tmp_path / "git-was-called"
    script = trap / "git"
    script.write_text(f"#!/bin/sh\ntouch {marker}\nexit 1\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{trap}{os.pathsep}{os.environ.get('PATH', '')}")
    before = os.getcwd()
    lines = pcc.build(ctx(tree, ["src/core/a.py", "tools/x.py"]))
    assert os.getcwd() == before
    assert not marker.exists()
    assert not [ln for ln in lines if "git" in ln.detail.lower() and ln.state.startswith("unknown")]
    assert by_label(lines)["1 finalized and frontmatter"].state == pcc.PASS


def test_t16_in_tree_restores_cwd_after_an_exception(tmp_path: Path) -> None:
    before = os.getcwd()
    with pytest.raises(RuntimeError):
        with pcc._in_tree(tmp_path):
            assert Path.cwd() == tmp_path.resolve()
            raise RuntimeError("check raised")
    assert os.getcwd() == before


def test_t16_a_raising_check_inside_the_tree_restores_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    make_tree(tmp_path)
    monkeypatch.setattr(pcc.dcs, "check_ticket_finalized", lambda tid: 1 / 0)
    before = os.getcwd()
    line = by_label(pcc.build(ctx(tmp_path, [])))["1 finalized and frontmatter"]
    assert line.state == "unknown (read failed: ZeroDivisionError)" and os.getcwd() == before


# --------------------------------------------------------------------------- T17 floor from the closer's run


@pytest.mark.parametrize("summary,expected", [
    ("Result: done. No command here.", "no command recorded"),
    ("Record: `pytest tests/tools/ -p no:randomly`", "named"),
    ("Record: `pytest tests/tools/test_a.py tests/tools/test_b.py`", "partial (files only)"),
    ("Record: `pytest tests/unit/core`", "not named"),
    ("Record: `python3 -m tools.delivery.ci_lanes --run`", "ci_lanes run claimed"),
    ("- pytest tests/tools -q (no backticks)", "named"),
    ("Result: no pytest run, by dispatch; tool checks only.", "no command recorded"),
    ("Record: python3 -m pytest tests/tools -q", "named"),
    ("1. uv run pytest tests/tools/test_a.py", "partial (files only)"),
])
def test_t17_closer_floor_values(summary: str, expected: str) -> None:
    body = f"## Test Summary\n{summary}\n\n## Files Changed\nx\n"
    assert pcc.floor_from_closer(body, ["tests/tools/"]) == [("tests/tools/", expected)]


def test_t17_closer_floor_is_labelled_self_reported_and_prints_no_summary_text(tmp_path: Path) -> None:
    secret = "UNIQUE-SUMMARY-PROSE-42"
    make_tree(tmp_path, test_summary=f"{secret} `pytest tests/tools/`")
    lines = pcc.build(ctx(tmp_path, ["tools/x.py"]))
    closer = [ln for ln in lines if ln.section == "floor (closer's run, self-reported)"]
    assert [(ln.label, ln.state) for ln in closer] == [("TCK-A tests/tools/", "named")]
    assert secret not in pcc.render(lines)


# --------------------------------------------------------------------------- T18 "required" means owner practice


def test_t18_jobs_text_qualifies_every_required(tmp_path: Path) -> None:
    """Scope: text this module writes (its string literals and the rendered header). v4: every use of "required" must
    carry "not required by branch protection" or the "branch-protection-required ... deferred" clause; "owner practice"
    appears nowhere. Evidence quoted from a reused done_checker check (e.g. "required with ## Disposition") is not scanned."""
    def qualified(x: str) -> bool:
        low = x.lower()
        return "not required by branch protection" in low or ("branch-protection-required" in low and "deferred" in low)

    import ast

    source = ast.parse((REPO / "tools" / "gate_checks" / "post_close_check.py").read_text(encoding="utf-8"))
    strings = [n.value for n in ast.walk(source) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    docstrings = {ast.get_docstring(n) for n in ast.walk(source)
                  if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(n)}
    offending = [x for x in strings if x.strip() not in {d.strip() for d in docstrings}
                 and (("required" in x.lower() and not qualified(x)) or "owner practice" in x.lower())]
    assert offending == []
    make_tree(tmp_path)
    # Evidence rows carry pytest's tmp_path, which takes the first 30 characters of this test's name (here "required");
    # mask it so the full render stays scanned (every line, not only the header).
    rendered = pcc.render(pcc.build(ctx(tmp_path, []))).replace(str(tmp_path), "<tmp>")
    header = [ln for ln in rendered.splitlines() if "required" in ln.lower()]
    assert header and all("owner practice" not in ln.lower() and qualified(ln) for ln in header)


def test_line_shape_is_a_dataclass_of_strings() -> None:
    assert Line("s", "l", "pass").detail == "" and Job("j", "", set()).paths == set()


# TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE removed the real `simq-grade-drift` job (the nightly is its own workflow), so no real
# test.yml job uses the main/schedule-only `if:` any more; the event-limited rule stays covered by the synthetic fixture at the top of this file.


def test_f1_real_jobs_carry_their_display_names() -> None:
    jobs = {j.name: j for j in pcc.parse_jobs((REPO / pcc.WORKFLOW_REL).read_text(encoding="utf-8"))}
    assert jobs["unit-infra"].display == "Unit · infra / observability"
    assert jobs["unit-infra"].matches_api_name("Unit · infra / observability")
    assert not jobs["unit-infra"].matches_api_name("unit-infra")


# --------------------------------------------------------------------------- condition 6 (closure record)


def _closure(root: Path, tid: str, n: int, week: str = "2026-W51", body: str | None = None) -> None:
    d = root / AGENT_MONITORING / "closures" / week
    d.mkdir(parents=True, exist_ok=True)
    text = body if body is not None else json.dumps({"schema": 1, "closure_id": f"{tid}#c{n}"})
    (d / f"{tid}.c{n}.json").write_text(text, encoding="utf-8")


def test_condition_6_recorded_when_one_record(tmp_path: Path) -> None:
    make_tree(tmp_path)
    _closure(tmp_path, "TCK-A", 1)
    assert by_label(pcc.build(ctx(tmp_path, [])))["6 closure record"].state == pcc.RECORDED


def test_condition_6_duplicate_reports_file_count_across_weeks(tmp_path: Path) -> None:
    make_tree(tmp_path)
    _closure(tmp_path, "TCK-A", 1, "2026-W50")
    _closure(tmp_path, "TCK-A", 2, "2026-W51")
    assert by_label(pcc.build(ctx(tmp_path, [])))["6 closure record"].state == "recorded (2 files)"


def test_condition_6_unparseable_only_is_flagged(tmp_path: Path) -> None:
    make_tree(tmp_path)
    _closure(tmp_path, "TCK-A", 1, body="{not json")
    assert by_label(pcc.build(ctx(tmp_path, [])))["6 closure record"].state == pcc.FLAG


# --------------------------------------------------------------------------- batching (ride-along)

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
CLOSED = "/repos/o/r/pulls?state=closed"
THIS = "/repos/o/r/pulls/7"


def merged(number: int, hours_ago: float, ref: str = "aw-other", body: str = "") -> dict:
    when = (NOW - timedelta(hours=hours_ago)).isoformat()
    return {"number": number, "merged_at": when, "head": {"ref": ref}, "body": body}


def batching(tmp_path: Path, routes: dict, *, changed: list[str] | None = None, ref: str = "aw-mine",
             api: bool = True) -> Line:
    c = ctx(tmp_path, ["agent-working/tickets/done/TCK-X.md"] if changed is None else changed,
            api=fake_api(routes) if api else None)
    c.head_ref = ref
    return pcc.batching_line(c, now=NOW)


NO_CODE = (200, [{"filename": "agent-working/tickets/done/TCK-Y.md"}])


def test_batching_t1_flags_a_recent_no_code_merge_on_the_same_track(tmp_path: Path) -> None:
    line = batching(tmp_path, {THIS: (200, {"body": ""}), CLOSED: (200, [merged(9, 3)]),
                               "/repos/o/r/pulls/9/files": NO_CODE})
    assert line.state == pcc.FLAG and "#9" in line.detail and "agent-working" in line.detail


@pytest.mark.parametrize("other,files", [
    (merged(9, 30), NO_CODE),                       # older than 24 h
    (merged(9, 3, ref="rpg-x"), NO_CODE),            # another track
    (merged(9, 3), (200, [{"filename": "src/a.py"}])),  # game code
    (merged(9, 3, body="Standalone: evidence"), NO_CODE),  # T6: the other PR declared its exception
])
def test_batching_t2_t6_passes_when_nothing_to_ride_with(tmp_path: Path, other: dict, files: tuple) -> None:
    line = batching(tmp_path, {THIS: (200, {"body": ""}), CLOSED: (200, [other]), "/repos/o/r/pulls/9/files": files})
    assert line.state == pcc.PASS


@pytest.mark.parametrize("path", ["src/x.py", "frontend/a.ts", "data/a.json", "docs/mechanics/a.md", "docs/engine/a.md",
                                  "docs/parity_ledger/a.yaml", "docs/world_rules/a.md"])
def test_batching_t3_game_code_is_na_without_an_api_call(tmp_path: Path, path: str) -> None:
    calls: list[str] = []
    c = ctx(tmp_path, [path], api=fake_api({}, calls))
    assert pcc.batching_line(c, now=NOW).state == "NA (game code)" and calls == []


@pytest.mark.parametrize("routes,api", [
    ({THIS: (500, None)}, True),
    ({THIS: (200, {"body": ""}), CLOSED: (500, None)}, True),
    ({THIS: (200, {"body": ""}), CLOSED: (200, [merged(9, 3)]), "/repos/o/r/pulls/9/files": (403, None)}, True),
    ({}, False),
])
def test_batching_t4_failed_reads_are_unknown_never_pass(tmp_path: Path, routes: dict, api: bool) -> None:
    assert batching(tmp_path, routes, api=api).state.startswith("unknown (")


def test_batching_t5_standalone_reason_passes(tmp_path: Path) -> None:
    line = batching(tmp_path, {THIS: (200, {"body": "x\nStandalone: unblocks rpg-implementer\n"})})
    assert line.state == "pass (standalone: unblocks rpg-implementer)"


@pytest.mark.parametrize("ref,changed,expected", [
    ("aw-foo", [], ("agent-working", "prefix")),
    ("agent-working-foo", [], ("agent-working", "prefix")),
    ("rpg-planner-x", [], ("rpg", "prefix")),
    ("testing-y", [], ("testing", "prefix")),
    ("foo-bar", ["src/a.py"], ("rpg", "route")),
    ("foo-bar", ["agent-working/tickets/done/TCK-X.md"], (None, "")),
])
def test_batching_t7_track(ref: str, changed: list[str], expected: tuple) -> None:
    assert pcc.track_of(ref, changed) == expected


def test_batching_t8_a_raising_line_leaves_the_rest_and_main_exits_zero(tmp_path: Path, monkeypatch, capsys) -> None:
    make_tree(tmp_path)
    c = ctx(tmp_path, [])
    base = by_label(pcc.build(c))
    monkeypatch.setattr(pcc, "batching_line", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("boom")))
    lines = by_label(pcc.build(c))
    assert lines["batching (ride-along)"].state == "unknown (read failed: RuntimeError)"
    assert {k: v for k, v in lines.items() if k != "batching (ride-along)"} == {
        k: v for k, v in base.items() if k != "batching (ride-along)"}
    monkeypatch.setattr(pcc, "context_from_env", lambda *_a, **_k: c)
    assert pcc.main(["ci", "--root", str(tmp_path)]) == 0


def test_batching_t9_over_the_cap_is_unknown(tmp_path: Path) -> None:
    many = [merged(100 + n, 1) for n in range(pcc.OD12_MAX_PRS + 1)]
    line = batching(tmp_path, {THIS: (200, {"body": ""}), CLOSED: (200, many)})
    assert line.state.startswith("unknown (") and "cap" in line.state


def test_batching_paging_stops_once_a_page_is_older_than_the_window(tmp_path: Path) -> None:
    old = (NOW - timedelta(hours=40)).isoformat()
    page1 = [{**merged(100 + n, 40), "updated_at": old} for n in range(100)]
    calls: list[str] = []
    c = ctx(tmp_path, ["agent-working/tickets/done/TCK-X.md"], api=fake_api(
        {THIS: (200, {"body": ""}), CLOSED: (200, page1), "/repos/o/r/pulls?state=closed&sort=updated&direction=desc"
                                                          "&per_page=100&page=2": (200, [])}, calls))
    c.head_ref = "aw-mine"
    assert pcc.batching_line(c, now=NOW).state == pcc.PASS
    assert not any("page=2" in x for x in calls)
